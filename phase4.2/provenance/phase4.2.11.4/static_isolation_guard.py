#!/usr/bin/env python3
"""Static preflight for the isolated synthetic authorization test package.

This script inspects source only. It does not import project packages or run tests.
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
TEST_DIR = REPO / "tests" / "owner_edit_authorization_synthetic"
PROTOCOL_DIR = HERE.parent
EXPECTED_TESTS = {"test_ledger_transactions.py", "test_protocol_contract.py"}
ALLOWED_ROOT_MODULES = {
    "__future__", "ast", "copy", "json", "hashlib", "re", "sqlite3", "contextlib",
    "datetime", "pathlib", "typing", "tempfile", "unittest", "multiprocessing", "os",
    "concurrent", "threading", "owner_edit_authorization_v1", "fixtures",
}
FORBIDDEN_IMPORT_PREFIXES = (
    "phase4_2.migration", "phase4.2.migration", "scripts.", "tests.test_phase4_2_9_validator_integrity",
    "test_phase4_2_9_validator_integrity", "phase4_2_10", "phase4_2_11_2",
)
FORBIDDEN_CALLS = {
    "copytree", "copyfile", "copy2", "_copy_project", "_load_record", "_write_record",
    "subprocess", "system", "popen", "check_call", "check_output", "run_validator",
}
FORBIDDEN_TEST_TOKENS = ("K-P4-", "RC-02", "RC-03", "APPROVE_KNOWLEDGE")


def fail(message: str) -> None:
    raise SystemExit("ISOLATION_GUARD_FAIL: " + message)


def root_name(module: str) -> str:
    return module.split(".", 1)[0]


def main() -> None:
    if not TEST_DIR.is_dir() or not PROTOCOL_DIR.is_dir():
        fail("expected isolated package or verifier directory missing")
    py_files = sorted(path for path in TEST_DIR.glob("*.py") if path.name != "__pycache__")
    test_files = {path.name for path in py_files if path.name.startswith("test_")}
    if test_files != EXPECTED_TESTS:
        fail(f"test selection differs; expected={sorted(EXPECTED_TESTS)}, actual={sorted(test_files)}")
    if any(path.suffix != ".py" for path in TEST_DIR.iterdir() if path.is_file() and path.name != "__init__.py"):
        fail("unexpected non-Python artifact in isolated test package")

    scanned = {path: ast.parse(path.read_text(encoding="utf-8"), filename=str(path)) for path in py_files}
    verifier = PROTOCOL_DIR / "owner_edit_authorization_v1.py"
    scanned[verifier] = ast.parse(verifier.read_text(encoding="utf-8"), filename=str(verifier))
    dependency_report: dict[str, list[str]] = {}

    for path, tree in scanned.items():
        relative = str(path.relative_to(REPO))
        source = path.read_text(encoding="utf-8")
        if path.parent == TEST_DIR:
            for token in FORBIDDEN_TEST_TOKENS:
                if token in source:
                    fail(f"forbidden approval/candidate token {token!r} in {relative}")
        modules: set[str] = set()
        function_stack: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                function_stack.append(node.name)
            if isinstance(node, ast.Import):
                modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    modules.add(node.module)
            if isinstance(node, ast.Call):
                target = node.func.id if isinstance(node.func, ast.Name) else (
                    node.func.attr if isinstance(node.func, ast.Attribute) else ""
                )
                if target in FORBIDDEN_CALLS:
                    fail(f"forbidden copy/subprocess/validator call {target} in {relative}")
                if target in {"open", "read_text", "read_bytes", "write_text", "write_bytes", "unlink", "rmtree"}:
                    fail(f"direct file access or deletion call {target} in {relative}")
                if target == "_exit" and path.parent == TEST_DIR:
                    # The only accepted abrupt exit is the reviewed synthetic crash worker.
                    parent = next((n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
                                   and any(child is node for child in ast.walk(n))), None)
                    if parent is None or parent.name != "_crash_with_uncommitted_consume":
                        fail(f"unapproved process exit in {relative}")
            if isinstance(node, ast.Attribute) and node.attr in {"copytree", "copyfile", "copy2", "read_text", "read_bytes", "write_text", "write_bytes"}:
                fail(f"forbidden filesystem-copy/read/write attribute {node.attr} in {relative}")
            if path.parent == TEST_DIR and isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"resolve", "parents"}:
                fail(f"project-root discovery pattern in {relative}")

        names = sorted(modules)
        dependency_report[relative] = names
        for module in modules:
            if module.startswith(FORBIDDEN_IMPORT_PREFIXES):
                fail(f"forbidden dependency {module} imported by {relative}")
            if root_name(module) not in ALLOWED_ROOT_MODULES:
                fail(f"unreviewed dependency root {module} imported by {relative}")

    # The verifier itself must remain a pure local module with no network, GitHub,
    # migration, record-writer, canonical-generator, or subprocess dependencies.
    verifier_modules = dependency_report[str(verifier.relative_to(REPO))]
    if any(root_name(module) not in ALLOWED_ROOT_MODULES for module in verifier_modules):
        fail("verifier dependency set exceeds reviewed allowlist")
    if not verifier.is_file():
        fail("verifier source missing")

    result = {
        "status": "PASS_STATIC_ONLY",
        "test_files": sorted(test_files),
        "test_count": len(test_files),
        "scanned_python_files": sorted(str(path.relative_to(REPO)) for path in scanned),
        "dependencies": dependency_report,
        "prohibited_test_import": False,
        "validator_subprocess": False,
        "project_tree_copy_or_candidate_file_io": False,
        "note": "Static AST inspection only; no tests, validators, correction transforms, or historical test modules executed.",
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
