"""Canonical knowledge retrieval core, evolved from the Phase 3 CLI.

Operational reads are pinned to origin/main and use the Phase 4.2 JSONL and
per-record files directly. No legacy index, adapter, or caller-supplied record
list is an operational input. Approval and integrity failures fail closed.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, Callable

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover - production must fail closed
    Draft202012Validator = None  # type: ignore[assignment,misc]

MAIN_REF = "origin/main"
CANONICAL_PATH = "phase4.2/migration/canonical_records.jsonl"
RECORDS_DIR = "phase4.2/migration/records"
SCHEMA_PATH = "phase4.2/schema/knowledge-record.schema.json"
REGISTRY_PATH = "phase4.2/migration/source_registry_snapshot.json"
SOURCE_NOTE_PATH = "phase4.2/provenance/pr8_source_evidence_notes.md"
GITHUB_REPOSITORY = "manususer999-cyber/autonomous-trading-intelligence"
TRUSTED_OWNER_ID = 342210640  # pinned from the existing Phase 4.2.4 trust candidate
APPROVAL_REF_RE = re.compile(
    r"^https://github\.com/manususer999-cyber/autonomous-trading-intelligence/pull/(\d+)#issuecomment-(\d+)$"
)
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
SHA64_RE = re.compile(r"^[0-9a-f]{64}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
ACCEPTED_DISPOSITIONS = {"RETAIN_WITHIN_SCOPE", "NARROW"}
ACCEPTED_SUPPORT = {"DIRECT_SUPPORT_WITHIN_SCOPE", "PARTIAL_SUPPORT_NARROW"}
APPROVAL_EXCLUDED_FIELDS = {"knowledge_state", "approval_state", "knowledge_layer", "review_history"}


class RuntimeIntegrityError(RuntimeError):
    """Pinned data or repository integrity could not be established."""


@dataclass(frozen=True)
class PinnedCorpus:
    root: Any
    commit: str
    records: tuple[dict[str, Any], ...]
    schema_validator: Any
    source_registry: dict[str, dict[str, Any]]
    source_note: bytes
    source_note_sha256: str
    per_record_bytes: dict[str, bytes]


def _git(root: Any, *args: str, text: bool = True) -> str | bytes:
    try:
        value = subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE)
        return value.decode("utf-8") if text else value
    except (OSError, subprocess.CalledProcessError) as exc:
        raise RuntimeIntegrityError("git_read_failed") from exc


def _blob(root: Any, commit: str, path: str) -> bytes:
    posix = PurePosixPath(path)
    if posix.is_absolute() or ".." in posix.parts or "\\" in path:
        raise RuntimeIntegrityError("unsafe_repository_path")
    value = _git(root, "show", f"{commit}:{path}", text=False)
    assert isinstance(value, bytes)
    return value


def _parse_json(data: bytes, label: str) -> Any:
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeIntegrityError(f"invalid_json:{label}") from exc


def load_pinned_main(root: Any, expected_commit: str) -> PinnedCorpus:
    """Read only blobs reachable from the exact current origin/main commit."""
    if not SHA40_RE.fullmatch(expected_commit):
        raise RuntimeIntegrityError("invalid_expected_main_commit")
    actual = str(_git(root, "rev-parse", MAIN_REF)).strip()
    if actual != expected_commit:
        raise RuntimeIntegrityError("main_commit_mismatch")
    _git(root, "cat-file", "-e", f"{actual}^{{commit}}")
    try:
        canonical_raw = _blob(root, actual, CANONICAL_PATH)
    except RuntimeIntegrityError as exc:
        if "git_read_failed" in str(exc):
            return PinnedCorpus(root, actual, (), None, {}, b"", "", {})
        raise
    schema_raw = _blob(root, actual, SCHEMA_PATH)
    registry_raw = _blob(root, actual, REGISTRY_PATH)
    note = _blob(root, actual, SOURCE_NOTE_PATH)
    if Draft202012Validator is None:
        raise RuntimeIntegrityError("jsonschema_dependency_missing")
    schema = _parse_json(schema_raw, "schema")
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    registry_doc = _parse_json(registry_raw, "source_registry_snapshot")
    rows = registry_doc.get("rows") if isinstance(registry_doc, dict) else None
    if not isinstance(rows, list):
        raise RuntimeIntegrityError("invalid_source_registry_rows")
    registry: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("source_id"), str):
            raise RuntimeIntegrityError("invalid_source_registry_row")
        sid = row["source_id"]
        if sid in registry:
            raise RuntimeIntegrityError("duplicate_source_registry_id")
        registry[sid] = row

    records: list[dict[str, Any]] = []
    per_record_bytes: dict[str, bytes] = {}
    seen_ids: set[str] = set()
    for line_number, line in enumerate(canonical_raw.decode("utf-8").splitlines(), 1):
        if not line.strip():
            raise RuntimeIntegrityError(f"blank_canonical_jsonl_line:{line_number}")
        item = _parse_json(line.encode("utf-8"), f"canonical_jsonl_line_{line_number}")
        if not isinstance(item, dict):
            raise RuntimeIntegrityError(f"canonical_row_not_object:{line_number}")
        kid = item.get("knowledge_id")
        if not isinstance(kid, str) or not ID_RE.fullmatch(kid) or kid in seen_ids:
            raise RuntimeIntegrityError("invalid_or_duplicate_knowledge_id")
        seen_ids.add(kid)
        record_path = f"{RECORDS_DIR}/{kid}.json"
        single_raw = _blob(root, actual, record_path)
        single = _parse_json(single_raw, record_path)
        if single != item:
            raise RuntimeIntegrityError(f"jsonl_per_record_mismatch:{kid}")
        per_record_bytes[kid] = single_raw
        records.append(item)

    tree_listing = str(_git(root, "ls-tree", "-r", "--name-only", actual, "--", RECORDS_DIR))
    paths = {line.strip() for line in tree_listing.splitlines() if line.strip()}
    expected_paths = {f"{RECORDS_DIR}/{kid}.json" for kid in seen_ids}
    if paths != expected_paths:
        raise RuntimeIntegrityError("canonical_record_file_set_mismatch")

    return PinnedCorpus(
        root=root,
        commit=actual,
        records=tuple(records),
        schema_validator=validator,
        source_registry=registry,
        source_note=note,
        source_note_sha256=hashlib.sha256(note).hexdigest(),
        per_record_bytes=per_record_bytes,
    )


def _json_scalar_set(value: Any) -> set[str]:
    if isinstance(value, str):
        raw = re.split(r"[|;,]", value)
        return {part.strip().casefold() for part in raw if part.strip()}
    if isinstance(value, list):
        return {str(part).strip().casefold() for part in value if str(part).strip()}
    return set()


def _identity_errors(ref: dict[str, Any], registry: dict[str, Any], note_sha: str, note_text: str) -> list[str]:
    errors: list[str] = []
    sid = ref.get("source_id")
    if not isinstance(sid, str) or sid not in registry:
        return ["source_not_in_pinned_registry"]
    row = registry[sid]
    field_pairs = (
        ("title", "title"),
        ("provider_or_author", "author_or_provider"),
        ("uri", "url"),
        ("source_type", "source_type"),
        ("published_at_utc", "published_at_utc"),
        ("retrieved_at_utc", "retrieved_at_utc"),
        ("registry_claim_scope", "claim_scope"),
        ("archive_hash", "archive_hash"),
        ("quality_notes", "quality_notes"),
        ("registry_status", "status"),
    )
    for source_field, registry_field in field_pairs:
        if ref.get(source_field) != row.get(registry_field):
            errors.append(f"source_registry_identity_mismatch:{sid}:{source_field}")
    if f"### {sid} —" not in note_text and f"### {sid} " not in note_text:
        errors.append(f"source_id_missing_from_evidence_note:{sid}")
    if not str(ref.get("claim_locator", "")).strip():
        errors.append(f"source_locator_missing:{sid}")
    if not str(ref.get("support_verdict", "")).strip():
        errors.append(f"source_support_verdict_missing:{sid}")
    return errors


def record_integrity_errors(record: dict[str, Any], corpus: PinnedCorpus) -> list[str]:
    """Validate schema, canonical duplication, provenance and conflict integrity."""
    errors: list[str] = []
    if corpus.schema_validator is None:
        return ["schema_validator_unavailable"]
    errors.extend(f"schema:{e.json_path}:{e.validator}" for e in corpus.schema_validator.iter_errors(record))
    kid = record.get("knowledge_id", "<missing>")
    note_text = corpus.source_note.decode("utf-8", errors="replace")
    record_sources = record.get("record_sources")
    if not isinstance(record_sources, list) or not record_sources:
        return sorted(set(errors + ["record_sources_missing"]))
    source_by_id: dict[str, dict[str, Any]] = {}
    for ref in record_sources:
        if not isinstance(ref, dict):
            errors.append("record_source_not_object")
            continue
        sid = ref.get("source_id")
        if not isinstance(sid, str) or sid in source_by_id:
            errors.append("duplicate_or_invalid_record_source_id")
            continue
        source_by_id[sid] = ref
        errors.extend(_identity_errors(ref, corpus.source_registry, corpus.source_note_sha256, note_text))

    claims = record.get("claims")
    if not isinstance(claims, list) or not claims:
        errors.append("claims_missing")
        claims = []
    claim_ids: set[str] = set()
    retrieval = record.get("retrieval", {})
    search_fields = retrieval.get("search_fields", []) if isinstance(retrieval, dict) else []
    searchable_values = " ".join(
        str(f.get("value", "")) for f in search_fields if isinstance(f, dict)
    ).casefold()
    for claim in claims:
        if not isinstance(claim, dict):
            errors.append("claim_not_object")
            continue
        cid = claim.get("claim_id")
        if not isinstance(cid, str) or cid in claim_ids:
            errors.append("duplicate_or_invalid_claim_id")
        claim_ids.add(cid if isinstance(cid, str) else "")
        if claim.get("review_disposition") not in ACCEPTED_DISPOSITIONS:
            errors.append(f"claim_not_operational:{cid}")
        if claim.get("reviewer_support_verdict") not in ACCEPTED_SUPPORT:
            errors.append(f"claim_support_not_operational:{cid}")
        if claim.get("evidence_strength") not in {"STRONG", "MODERATE", "WEAK"}:
            errors.append(f"claim_evidence_unassessed:{cid}")
        if claim.get("reviewer_support_verdict") not in ACCEPTED_SUPPORT:
            errors.append(f"claim_support_verdict_not_operational:{cid}")
        refs = claim.get("source_refs")
        if not isinstance(refs, list) or not refs:
            errors.append(f"claim_source_refs_missing:{cid}")
            continue
        for ref in refs:
            if not isinstance(ref, dict):
                errors.append(f"claim_source_ref_invalid:{cid}")
                continue
            sid = ref.get("source_id")
            if sid not in source_by_id:
                errors.append(f"claim_source_not_in_record_sources:{cid}:{sid}")
                continue
            parent = source_by_id[sid]
            for field in (
                "title", "provider_or_author", "uri", "source_type", "published_at_utc",
                "retrieved_at_utc", "registry_claim_scope", "archive_hash", "quality_notes", "registry_status"
            ):
                if ref.get(field) != parent.get(field):
                    errors.append(f"claim_source_disagrees_with_record_source:{cid}:{sid}:{field}")
            errors.extend(_identity_errors(ref, corpus.source_registry, corpus.source_note_sha256, note_text))
            if ref.get("support_verdict") not in ACCEPTED_SUPPORT:
                errors.append(f"claim_source_support_not_operational:{cid}:{sid}")
            if claim.get("reviewer_support_verdict") == "DIRECT_SUPPORT_WITHIN_SCOPE" and ref.get("support_verdict") == "PARTIAL_SUPPORT_NARROW":
                errors.append(f"claim_support_overstates_source:{cid}:{sid}")
        text = str(claim.get("text", "")).casefold()
        if claim.get("review_disposition") in {"SUSPEND", "REJECT"} and text and text in searchable_values:
            errors.append(f"suspended_claim_in_retrieval:{cid}")

    relationships = record.get("relationships", [])
    all_ids = {item.get("knowledge_id") for item in corpus.records if isinstance(item, dict)}
    for relation in relationships if isinstance(relationships, list) else []:
        if not isinstance(relation, dict):
            errors.append("relationship_not_object")
            continue
        target = relation.get("target_id")
        if target not in all_ids:
            errors.append(f"relationship_target_missing:{target}")
        if relation.get("relation_type") in {"CONFLICTS_WITH", "SUPERSEDED_BY"} and relation.get("status") == "OPEN":
            errors.append(f"open_conflict_or_supersession:{relation.get('relation_type')}:{target}")
        if relation.get("relation_type") == "SUPERSEDES" and relation.get("status") == "OPEN":
            errors.append(f"open_supersession:{target}")
    for other in corpus.records:
        if not isinstance(other, dict):
            continue
        other_relations = other.get("relationships", [])
        for relation in other_relations if isinstance(other_relations, list) else []:
            if not isinstance(relation, dict):
                continue
            if relation.get("target_id") == kid and relation.get("status") == "OPEN" and relation.get("relation_type") in {"CONFLICTS_WITH", "SUPERSEDED_BY"}:
                errors.append(f"incoming_open_conflict_or_supersession:{other.get('knowledge_id')}:{relation.get('relation_type')}")
    return sorted(set(errors))


def _approval_fingerprint(record: dict[str, Any]) -> str:
    normalized = {k: v for k, v in record.items() if k not in APPROVAL_EXCLUDED_FIELDS}
    return hashlib.sha256(json.dumps(normalized, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def _git_approval_payload(root: Any, commit: str, record_path: str) -> dict[str, Any]:
    raw = _blob(root, commit, record_path)
    value = _parse_json(raw, "historical_approval_record")
    if not isinstance(value, dict):
        raise RuntimeIntegrityError("historical_approval_record_not_object")
    return value


def _is_ancestor(root: Any, ancestor: str, descendant: str) -> bool:
    try:
        subprocess.check_call(["git", "merge-base", "--is-ancestor", ancestor, descendant], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def _gh_json(endpoint: str) -> dict[str, Any]:
    try:
        result = subprocess.run(["gh", "api", "--hostname", "github.com", endpoint], text=True, capture_output=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeIntegrityError("github_read_failed") from exc
    if result.returncode != 0:
        raise RuntimeIntegrityError("github_read_failed")
    try:
        value = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeIntegrityError("github_response_invalid_json") from exc
    if not isinstance(value, dict):
        raise RuntimeIntegrityError("github_response_not_object")
    return value


def verify_live_owner_approval(record: dict[str, Any], event: dict[str, Any], corpus: PinnedCorpus) -> tuple[bool, str]:
    """Authenticate the exact owner PR comment and ensure its approved payload is not stale."""
    ref = event.get("reference")
    match = APPROVAL_REF_RE.fullmatch(ref if isinstance(ref, str) else "")
    if not match:
        return False, "approval_reference_invalid"
    pr_number, comment_number = match.groups()
    event_commit = event.get("commit_sha")
    if not isinstance(event_commit, str) or not SHA40_RE.fullmatch(event_commit):
        return False, "approval_commit_invalid"
    if not _is_ancestor(corpus.root, event_commit, corpus.commit):
        return False, "approval_commit_not_ancestor_of_pinned_main"
    record_path = f"{RECORDS_DIR}/{record.get('knowledge_id')}.json"
    try:
        historical = _git_approval_payload(corpus.root, event_commit, record_path)
    except RuntimeIntegrityError:
        return False, "approved_record_revision_unavailable"
    if _approval_fingerprint(historical) != _approval_fingerprint(record):
        return False, "approval_content_stale_or_changed"

    try:
        repository = _gh_json(f"repos/{GITHUB_REPOSITORY}")
        pull = _gh_json(f"repos/{GITHUB_REPOSITORY}/pulls/{pr_number}")
        comment = _gh_json(f"repos/{GITHUB_REPOSITORY}/issues/comments/{comment_number}")
    except RuntimeIntegrityError as exc:
        return False, str(exc)
    owner = repository.get("owner")
    base = pull.get("base")
    base_repo = base.get("repo") if isinstance(base, dict) else None
    user = comment.get("user")
    if not isinstance(owner, dict) or owner.get("type") != "User" or owner.get("id") != TRUSTED_OWNER_ID:
        return False, "repository_owner_identity_unverified"
    if repository.get("full_name", "").casefold() != GITHUB_REPOSITORY.casefold():
        return False, "repository_identity_mismatch"
    if pull.get("number") != int(pr_number) or pull.get("merged") is not True:
        return False, "approval_pr_not_merged"
    if not isinstance(base, dict) or base.get("ref") != "main" or not isinstance(base_repo, dict) or base_repo.get("full_name", "").casefold() != GITHUB_REPOSITORY.casefold():
        return False, "approval_pr_base_not_canonical_main"
    expected_body = f"APPROVE_KNOWLEDGE {record.get('knowledge_id')}@{record.get('revision')}"
    if not isinstance(user, dict) or user.get("type") != "User" or user.get("id") != TRUSTED_OWNER_ID or user.get("login") != owner.get("login"):
        return False, "approval_comment_author_not_repository_owner"
    if comment.get("body", "").strip() != expected_body or comment.get("html_url") != ref:
        return False, "approval_comment_does_not_match_record_revision"
    if comment.get("created_at") != event.get("timestamp_utc"):
        return False, "approval_timestamp_mismatch"
    issue_url = comment.get("issue_url", "")
    if not isinstance(issue_url, str) or not issue_url.endswith(f"/issues/{pr_number}"):
        return False, "approval_comment_pr_mismatch"
    actor = f"github:{owner.get('login')}:{TRUSTED_OWNER_ID}"
    if event.get("actor") != actor:
        return False, "approval_event_actor_mismatch"
    return True, "authenticated_current_owner_approval"


def lifecycle_errors(record: dict[str, Any], corpus: PinnedCorpus,
                     approval_verifier: Callable[[dict[str, Any], dict[str, Any], PinnedCorpus], tuple[bool, str]] = verify_live_owner_approval) -> list[str]:
    errors: list[str] = []
    if record.get("knowledge_state") != "APPROVED":
        errors.append(f"knowledge_state_not_approved:{record.get('knowledge_state', 'missing')}")
    if record.get("approval_state") != "APPROVED":
        errors.append(f"approval_state_not_approved:{record.get('approval_state', 'missing')}")
    if record.get("knowledge_layer") != "OPERATIONAL_KNOWLEDGE":
        errors.append("knowledge_layer_not_operational")
    if record.get("migration_state") in {"QUARANTINED", "UNRESOLVED"}:
        errors.append(f"migration_state_not_operational:{record.get('migration_state')}")
    claims = record.get("claims")
    if not isinstance(claims, list):
        errors.append("claims_invalid_for_provenance_gate")
    else:
        for index, claim in enumerate(claims):
            if not isinstance(claim, dict) or not isinstance(claim.get("unresolved_source_labels"), list):
                errors.append(f"unresolved_source_labels_invalid:{index}")
            elif claim["unresolved_source_labels"]:
                errors.append("unresolved_source_labels_present")
                break
    history = record.get("review_history")
    if not isinstance(history, list):
        return errors + ["review_history_missing"]
    owners = [e for e in history if isinstance(e, dict) and e.get("event_type") == "OWNER_APPROVAL"]
    if len(owners) != 1:
        errors.append("exactly_one_owner_approval_event_required")
    if any(isinstance(e, dict) and e.get("event_type") in {"REVOCATION", "REJECTION"} for e in history):
        errors.append("approval_revoked_or_rejected_in_review_history")
    if owners:
        event = owners[0]
        outcome = event.get("outcome", "")
        if not re.fullmatch(r"STATE_TRANSITION:(?:DRAFT|VALIDATED_CANDIDATE)->APPROVED;APPROVAL:(?:PENDING|NOT_REQUESTED)->APPROVED", outcome if isinstance(outcome, str) else ""):
            errors.append("owner_approval_transition_invalid")
        if event.get("commit_sha") is None or not SHA40_RE.fullmatch(str(event.get("commit_sha"))):
            errors.append("owner_approval_commit_missing_or_invalid")
        approved, reason = approval_verifier(record, event, corpus)
        if not approved:
            errors.append(reason)
    return sorted(set(errors))


def _tokens(value: str) -> set[str]:
    return {part.casefold() for part in re.findall(r"[^\W_]+", value, flags=re.UNICODE) if len(part) > 1}


def scope_errors(record: dict[str, Any], packet: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required_packet = ("asset_or_domain", "market", "venue", "timeframe")
    missing = [key for key in required_packet if not str(packet.get(key, "")).strip()]
    if missing:
        return [f"packet_scope_missing:{'|'.join(missing)}"]
    scope = record.get("scope", {})
    if not isinstance(scope, dict):
        return ["record_scope_invalid"]
    checks = (
        ("asset_or_domain", "asset_or_domain"),
        ("market", "market"),
        ("venues", "venue"),
        ("timeframe", "timeframe"),
    )
    for scope_field, packet_field in checks:
        allowed = _json_scalar_set(scope.get(scope_field))
        value = str(packet.get(packet_field, "")).strip().casefold()
        if not allowed or value not in allowed:
            errors.append(f"scope_not_machine_matched:{scope_field}")
    for scope_field in ("data_fields", "units"):
        expected = _json_scalar_set(scope.get(scope_field))
        supplied = _json_scalar_set(packet.get(scope_field))
        if expected and not supplied:
            errors.append(f"packet_scope_missing:{scope_field}")
        elif expected and not expected.issubset(supplied):
            errors.append(f"scope_not_machine_matched:{scope_field}")
    return errors


def _evaluate_condition(condition: Any, packet: dict[str, Any], features: set[str]) -> bool | None:
    """Evaluate only the small, explicit predicate grammar; prose is not executable."""
    if not isinstance(condition, str):
        return None
    parts = condition.split(":")
    if len(parts) == 2 and parts[0] == "FEATURE_PRESENT":
        return parts[1].strip().casefold() in features
    if len(parts) == 3 and parts[0] == "SCOPE_EQUALS":
        field, expected = parts[1].strip(), parts[2].strip().casefold()
        if field not in {"asset_or_domain", "market", "venue", "timeframe", "units", "data_fields"}:
            return None
        actual = packet.get(field)
        values = _json_scalar_set(actual)
        return expected in values if values else False
    if len(parts) == 2 and parts[0] == "DATA_FIELD_PRESENT":
        return parts[1].strip().casefold() in _json_scalar_set(packet.get("data_fields"))
    return None


def applicability_errors(record: dict[str, Any], packet: dict[str, Any], features: set[str]) -> list[str]:
    errors: list[str] = []
    conditions = record.get("applicability_conditions")
    if not isinstance(conditions, list) or not conditions:
        errors.append("machine_applicability_conditions_missing")
        conditions = []
    for index, condition in enumerate(conditions):
        evaluated = _evaluate_condition(condition, packet, features)
        if evaluated is None:
            errors.append(f"applicability_condition_unparseable:{index}")
        elif not evaluated:
            errors.append(f"applicability_condition_not_met:{index}")
    for field, reason in (("exclusion_conditions", "exclusion_condition"), ("invalidation_conditions", "invalidation_condition")):
        conditions = record.get(field, [])
        if not isinstance(conditions, list):
            errors.append(f"{field}_invalid")
            continue
        for index, condition in enumerate(conditions):
            evaluated = _evaluate_condition(condition, packet, features)
            if evaluated is None:
                errors.append(f"{field}_unparseable:{index}")
            elif evaluated:
                errors.append(f"{reason}_met:{index}")
    return errors


def retrieve(records: tuple[dict[str, Any], ...], corpus: PinnedCorpus, packet: dict[str, Any], top_k: int = 10,
             approval_verifier: Callable[[dict[str, Any], dict[str, Any], PinnedCorpus], tuple[bool, str]] = verify_live_owner_approval) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    selected: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    features = packet.get("features")
    if not isinstance(features, list) or not features or not all(isinstance(x, str) for x in features):
        raise RuntimeIntegrityError("packet_features_must_be_nonempty_string_list")
    feature_set = {x.strip().casefold() for x in features if x.strip()}
    for record in records:
        kid = record.get("knowledge_id", "<missing>")
        reasons = record_integrity_errors(record, corpus)
        reasons.extend(lifecycle_errors(record, corpus, approval_verifier))
        reasons.extend(scope_errors(record, packet))
        reasons.extend(applicability_errors(record, packet, feature_set))
        retrieval = record.get("retrieval", {})
        if not isinstance(retrieval, dict):
            retrieval = {}
        classification = record.get("classification", {})
        if not isinstance(classification, dict):
            classification = {}
        identity = record.get("identity", {})
        if not isinstance(identity, dict):
            identity = {}
        fields = retrieval.get("search_fields", [])
        terms = retrieval.get("search_terms", [])
        fields = fields if isinstance(fields, list) else []
        terms = terms if isinstance(terms, list) else []
        tags = classification.get("concept_tags", [])
        aliases = identity.get("aliases", [])
        tags = tags if isinstance(tags, list) else []
        aliases = aliases if isinstance(aliases, list) else []
        searchable = " ".join(
            [str(x) for x in tags] + [str(x) for x in aliases]
            + [str(f.get("value", "")) for f in fields if isinstance(f, dict)]
            + [str(x) for x in terms]
        )
        matched = sorted(feature_set & _tokens(searchable))
        if not matched:
            reasons.append("no_exact_feature_match")
        item = {
            "knowledge_id": kid,
            "revision": record.get("revision"),
            "title": identity.get("title"),
            "knowledge_state": record.get("knowledge_state"),
            "approval_state": record.get("approval_state"),
            "knowledge_layer": record.get("knowledge_layer"),
            "matched_features": matched,
            "source_ids": sorted({s.get("source_id", "") for s in record.get("record_sources", []) if isinstance(s, dict)}),
            "reasons": sorted(set(reasons)),
        }
        if not reasons:
            item["claims"] = [
                {
                    "claim_id": claim["claim_id"],
                    "text": claim["text"],
                    "claim_type": claim["claim_type"],
                    "evidence_type": claim["evidence_type"],
                    "evidence_strength": claim["evidence_strength"],
                    "source_refs": claim["source_refs"],
                }
                for claim in record["claims"]
            ]
            item["scope"] = record["scope"]
            item["applicability_conditions"] = record["applicability_conditions"]
            item["exclusion_conditions"] = record["exclusion_conditions"]
            item["invalidation_conditions"] = record["invalidation_conditions"]
            selected.append(item)
        else:
            excluded.append(item)
    selected.sort(key=lambda x: x["knowledge_id"])
    return selected[:top_k], excluded
