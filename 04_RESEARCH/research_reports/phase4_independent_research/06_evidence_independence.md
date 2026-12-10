# Evidence Independence and Confluence — proposal research notes

**Research date:** 2026-12-10 (UTC)
**Domain:** Evidence Independence and Confluence
**Scope:** Independent evidence versus correlated indicators and repeated transformations; multiple testing/data snooping; the inferential limits of confluence.
**Repository context:** This is proposal research only. Per the task context, `main` currently contains only `README.md`; PR #7 is open and unmerged. Nothing in this note is canonical, approved, or a decision to change repository content. No GitHub or repository was changed.

## Synthesis

“Confluence” has no single statistical test or formal inferential meaning. The rigorous core is instead a set of distinct claims: independence is a property of a joint distribution, repeated exploration of a data set creates a selection/multiplicity problem, and combining test results supports a global hypothesis only when the tests and their dependence are handled by a valid procedure. More indicators, transformations, or nominal signals do not by themselves constitute more independent evidence.

The narrow proposal is three atomic concepts. First, evidence independence must be established at the level relevant to the inference, not inferred from different names, calculations, or data displays. Second, claims selected after repeated tests on shared data must account for the full search family and the selection process. Third, confluence may support rejection of a predeclared joint null under a valid combination rule; it does not, without further assumptions, establish that every constituent claim is true, that the signals identify one cause, or that a predictive/causal effect exists.

All three are suggested as **DRAFT** knowledge-core concepts, not approved rules. The core statistical definitions and methods have strong formal support, but domain-specific operational choices—what counts as one evidence unit, how lineage is recorded, which dependence model applies, and what a combined result permits—still need explicit policy and bounded tests. Suggested tests below are protocols only; none was run. No market data or market example was used. The small logic examples are synthetic and test definitions only, not trading edge.

## Proposed atomic concepts

### EC-01 — Independence is a joint-distribution claim, not an indicator-count claim

**Suggested status: DRAFT.** This is a stable mathematical distinction, but the project must define the unit of evidence and what evidence is required before a particular pair may be treated as independent.

**Definition and claim type.** For events A and B, independence means P(A∩B)=P(A)P(B). For random variables X and Y, it means their joint distribution factors into the product of the marginals. Zero correlation is weaker: for finite second moments, independence implies zero covariance, but zero covariance does not generally imply independence. A nonconstant deterministic transform f(X) is dependent on X. Therefore a second indicator computed as a transformation of the first input is not a new independent observation merely because its formula, name, scale, or display differs. This is a **mathematical/data definition**, not an empirical statement about any particular indicators.

The data-processing inequality sharpens the “repeated transformation” point: if target T, source X, and transformed representation Z form a Markov chain T→X→Z, then I(T;Z)≤I(T;X). A deterministic transformation can re-express information in X, but does not create additional information about T beyond X under that Markov condition. This does not imply every pair of distinct features from a common multi-dimensional data file is dependent; independent coordinates or conditionally independent measurements can exist. Independence must be assessed for the random quantities/test errors relevant to the stated inference, not guessed from common or different provenance alone.

**Logic.** Independence: P(A∩B)=P(A)P(B); equivalently, for random variables, F_X,Y(x,y)=F_X(x)F_Y(y) (with the corresponding density/mass factorization when available). If X,Y have finite variances, independence ⇒ Cov(X,Y)=0. The converse fails except under additional distributional conditions; jointly Gaussian variables are a familiar special case where zero covariance implies independence. For a Markov chain T→X→g(X), data processing gives I(T;g(X))≤I(T;X).

**What it permits inferring.**
- Independence may be assumed for a combination method only when justified by a design, a stated joint model, or relevant dependence analysis.
- An exact deterministic duplicate or nonconstant transformation of an input can be flagged as non-independent evidence from that input.
- Conditional or residual dependence analyses may help characterize incremental association, provided the conditioning set, target, sampling unit, and null are specified.

**What it forbids inferring.**
- A collection of differently named or differently parameterized indicators is not automatically a collection of independent pieces of evidence.
- Low or zero linear correlation alone does not establish independence.
- A failed-to-reject dependence test does not prove independence.
- Common provenance alone does not prove dependence among every pair of derived variables; nor does a transformation’s apparent novelty establish new information.
- A measured feature correlation is not automatically the dependence structure of the associated test statistics or errors.

**Apply when.** Indicators, features, signals, studies, evidence records, or test statistics are being counted or combined; when features are repeated transformations of common raw inputs; when independence is an assumption in a p-value or likelihood combination; when claims of “multiple confirmations” depend on source separation.

**Exclude when.** The task is only to describe or visualize a feature without making an independence/incremental-evidence claim; the measurements were generated by a design that already establishes independence and the inferential unit is unchanged; or the user is asking about causal identification (which requires separate causal assumptions and design).

**Synthetic logic example.** Let X be uniformly distributed on [−1,1] and let Y=|X|. X and Y have zero covariance by symmetry, but Y is a deterministic nonconstant function of X, so the pair is dependent. Treating “X” and “absolute-X indicator” as two independent confirmations would be invalid. This is a synthetic mathematical example only; it tests logic, not trading edge. [2]

**Counterexample / exclusion boundary.** If X₁ and X₂ are independent coordinates of a random vector and A=f(X₁), B=g(X₂), then A and B can be independent even though both came from the same file or data collection. Conversely, multivariate jointly Gaussian variables with zero covariance are independent. This is why lineage is a useful warning/provenance tool, not a universal substitute for a joint model. [2]

**Relationships.** EC-01 supplies the dependence assumptions required by EC-03. EC-02 explains why repeated search over correlated variants can inflate selection optimism even when one does not combine p-values. The terms “different source,” “different feature,” “low correlation,” “conditionally independent,” and “independent test” are not interchangeable. Data-processing constrains information about a target through a transformation, whereas statistical independence concerns a joint distribution; neither alone answers whether an empirical feature is useful.

**Alternatives or conflicts.** Pairwise correlation is easy to estimate but detects only linear association. Independence is a stronger, distribution-wide property. Tests of independence can have low power against some alternatives and depend on sampling assumptions. Provenance/dependency graphs make deterministic derivations auditable but cannot establish probabilistic independence. The Gaussian zero-correlation exception does not generalize to arbitrary distributions. No single diagnostic certifies independence in all settings.

**Evidence strength.** High for the definitions, the zero-correlation distinction, deterministic-function dependence, and data-processing theorem; lower for any proposed operational procedure that turns finite-sample diagnostics into a project-level “independent evidence” label. Sources [1]–[3] are NIST terminology, academic probability notes, and a standard information-theory textbook chapter. The CMU note is instructional rather than peer reviewed; it is used for the explicit counterexample, not as empirical evidence.

**Bounded falsifiable test protocol (proposal; not performed).** Freeze one dataset, one target, a maximum set of K evidence pairs, each pair’s raw-data lineage, and the exact claimed inferential unit. First, use the provenance graph to detect exact duplicates and deterministic transformations. Second, for the remaining pairs, preregister one dependence statistic and a valid null-resampling scheme for the sampling design; for time-ordered data, the protocol must specify blocks and cannot use exchangeability-breaking row shuffles. Use at most 10,000 valid resamples and control the K pairwise tests at familywise α=0.05 (for example, Holm). A rejected null or an exact deterministic relationship falsifies the claim that the pair is independent under the proposed model. Non-rejection leaves independence unresolved; it does not validate it. This audit tests a bounded claim on one frozen dataset only, not general independence or trading edge.

### EC-02 — Reuse of data for search requires accounting for selection

**Suggested status: DRAFT.** Data-snooping risk and multiple-testing corrections are established; which procedure applies depends on the search, dependence, sampling design, and inferential target. A fixed universal significance threshold is not supported.

**Definition and claim type.** White defines data snooping as using a given data set more than once for inference or model selection. If a researcher tries many models, parameter values, filters, horizons, or presentation choices and reports the best result, the reported result is selected from that search. Under a null where no candidate is genuinely superior, the maximum observed performance can still look favorable by chance. This is a **statistical selection mechanism** supported by formal theory; finance papers provide **empirical/methodological findings** about particular research populations and backtesting procedures, not universal constants.

White’s Reality Check tests a family-level null that the best model found in a search has no predictive superiority over a specified benchmark. Its bootstrap validity relies on regularity conditions for the data process, including stationarity and dependence/mixing and moment conditions. The method addresses a declared comparison family; it cannot correct choices absent from the recorded search family or repair invalid data, leakage, inappropriate benchmarks, or a mis-specified target.

Harvey, Liu, and Zhu’s published asset-pricing study argues that conventional t-statistic cutoffs ignore the history of tested factors and reports a higher hurdle for its setting. The commonly quoted t>3 result is the authors’ estimate for their factor-research context, not a universal cutoff for every domain, instrument, model, or test. They also note in the working-paper version that the number of unpublished tried factors is unobservable, and their framework makes modeling choices about which discoveries to include. Bailey et al.’s Probability of Backtest Overfitting (PBO) gives a strategy-selection framework based on combinatorially symmetric cross-validation. Its own algorithm presumes synchronized performance observations across trials and a metric estimable on subsets. PBO is a selection diagnostic, not an assurance of future profitability or a substitute for a genuinely untouched prospective test.

**Logic.** If M candidate results are examined and the reported statistic is chosen as max(T₁,…,T_M), its null distribution is not generally the null distribution of a single Tᵢ. Testing each candidate at nominal α and reporting a favorable result without accounting for selection does not preserve the single-test error interpretation. The exact inflation depends on the dependence structure and search process; independence is not required for selection bias to arise. Familywise, false-discovery, resampling, selective-inference, and out-of-sample approaches answer different questions and have different assumptions.

**What it permits inferring.**
- A result selected after repeated use of data needs an account of the full candidate family and selection steps.
- A predeclared family-level procedure can evaluate whether any candidate beats a specified benchmark under that procedure’s assumptions.
- An untouched, temporally valid sample can supply a separate confirmation if it was genuinely not used to design, select, or tune the result.
- A finite PBO estimate can characterize selection behavior under the CSCV procedure and data arrangement used.

**What it forbids inferring.**
- One unadjusted nominal p-value or an attractive backtest does not establish that the winner was not selected by chance.
- The HLZ t>3 asset-pricing threshold is not a universal domain-independent cutoff.
- A correction for a known list does not account for unrecorded variants, omitted failed trials, researcher degrees of freedom, or data leakage.
- A low PBO is not proof of forward profitability, absence of all overfitting, or suitability for deployment.
- A holdout that was consulted repeatedly is not untouched confirmation.

**Apply when.** Any result is selected from multiple candidate indicators, strategies, rules, assets, time windows, thresholds, model specifications, outcomes, or analytic decisions using shared data; reporting an optimum, “best” variant, or post hoc subgroup; comparing a chosen model against a benchmark; assessing the effect of strategy-selection search.

**Exclude when.** A single analysis was specified before observing the relevant data and no selection/search was done (although ordinary model assumptions still apply); the claim concerns descriptive exploration rather than confirmatory significance; or the unrecorded search universe is so incomplete that a correction would falsely imply known coverage. In the last case disclose the incompleteness rather than manufacture a numerical adjustment.

**Synthetic logic example.** Suppose M independent null statistics each has probability α of exceeding a one-sided threshold. The probability at least one exceeds is 1−(1−α)^M, which exceeds α for M>1. This illustrates the multiple-opportunity mechanism only. The independence and fixed-M setup are simplifying assumptions; it is not an empirical market example and it does not quantify any actual strategy’s bias.

**Counterexample / exclusion boundary.** If one model and one statistic were fully prespecified before a genuinely independent confirmation sample was collected, selection among in-sample variants need not contaminate the untouched confirmation statistic in the same way, assuming the confirmation data were not reused and the test assumptions hold. A large unreported search or repeated inspection of the holdout defeats that boundary.

**Relationships.** EC-02 applies whether candidate indicators are independent or highly correlated: correlation changes multiplicity calibration, but does not erase the fact of selection. EC-01 helps characterize dependence among candidate tests. EC-03 addresses combining evidence; correction for selection and combination of p-values are distinct tasks and may both be needed.

**Alternatives or conflicts.** Familywise error control (e.g., Bonferroni/stepwise procedures) controls the chance of any false rejection in a family under specified conditions; false-discovery-rate methods target the expected false fraction among rejections; White’s Reality Check addresses the best-performing model relative to a benchmark; PBO evaluates selection degradation through a resampling/cross-validation construction. These are not interchangeable. White’s test may be conservative in some settings; PBO relies on its partitioning/design assumptions; an external untouched sample answers a different question. The HLZ factor threshold is context-specific and cannot resolve how every search universe should be defined.

**Evidence strength.** High for the general data-snooping mechanism and the need to account for a declared search; high for the mathematical validity of appropriately specified correction procedures. Moderate for extrapolating finance-specific empirical recommendations outside their original settings. White is a peer-reviewed Econometrica article. HLZ is a peer-reviewed Review of Financial Studies paper; the full abstract and citation were accessible, while full-text access to the publisher paper was restricted in this retrieval. The NBER working-paper version was read for scope/limitations and is explicitly not treated as peer reviewed. Bailey et al. is a peer-reviewed Journal of Computational Finance paper; its detailed method was available through the authors’ open-access UC copy.

**Bounded falsifiable test protocol (proposal; not performed).** For one frozen research question and one bounded search family, record every candidate actually tried, including failed/deleted variants, the outcome, benchmark, sample, horizon, costs/metric if relevant, and selection rule. Before evaluating outcomes, choose the family-level procedure that matches the target; for predictive-superiority claims, one option is White’s Reality Check with an appropriate stationary bootstrap, but only if its time-series and moment conditions are defensible. Set α=0.05. The claim “the selected best candidate beats the benchmark” is rejected if the family-adjusted test does not reject; it is supported only conditionally on the declared family, benchmark, and assumptions if it does. Separately reserve one chronological confirmation interval that is not used in feature design or selection. This protocol is falsifiable for that fixed family and period; it does not establish universal predictive edge.

### EC-03 — Confluence supports only the joint hypothesis tested by a valid combination rule

**Suggested status: DRAFT.** Combining p-values is formally developed, but “confluence” is an informal label. The project should not use it as a free-standing inference rule; further domain testing is needed before defining what combined findings mean.

**Definition and claim type.** A formal p-value combination procedure starts with component null hypotheses H₀ᵢ and tests the global null H₀=∩ᵢH₀ᵢ against a specified alternative. In the common formulation, the alternative is “at least one component null is false.” Under independent, valid Uniform(0,1) p-values under H₀, Fisher’s statistic X²=−2Σᵢlog(pᵢ) has a chi-square distribution with 2k degrees of freedom. Thus, a calibrated combined p-value can reject the global null at its declared α. This is a **mathematical method and inferential scope**, not an empirical finding that a set of indicators has skill.

If the tests are dependent, the independent Fisher calibration is generally wrong. Depending on the dependence, ignoring it can make the combined test anti-conservative or conservative. Brown-style moment-matched approximations, generalized methods under model assumptions, effective-test adjustments, or an empirically generated null may be used where their assumptions fit. Cinar and Viechtbauer discuss dependence-aware approaches and identify distributional assumptions and limitations; Li et al. show that a commonly used gamma approximation can inflate type-I error in extreme tails under their studied dependent-statistic distributions. These are methodological results, not a blanket claim that every dependence correction works in every application.

The direction and meaning of a combined conclusion also matter. Fisher’s method on two-sided p-values can identify evidence against a global null without showing that effects point in the same direction. A global rejection does not establish that every component effect exists, that all indicators measure the same underlying cause, that evidence is independent, that a causal claim holds, or that predictive utility is economically material. If the claim is “all sources independently support the same directional proposition,” that is a different and stronger hypothesis requiring direction-compatible component tests, explicit source/evidence independence assumptions, and a procedure designed for that claim.

**Logic.** With pᵢ∼Uniform(0,1) under each component null and mutual independence, −2log(pᵢ)∼χ²₂ and the sum over i=1,…,k is χ²₂ₖ. The combined test’s global null is all H₀ᵢ true; its usual alternative is at least one false. Under dependence, the distribution of that sum is not generally χ²₂ₖ. The exact joint null or a justified approximation/resampling scheme must replace the independence calibration.

**What it permits inferring.**
- A valid, predeclared and correctly calibrated combination can reject the stated global null at its stated error rate.
- Dependence-aware combination can pool evidence when dependence is modeled or resampled under assumptions appropriate to the actual statistics and sampling design.
- Several heterogeneous studies may be synthesized if each input is valid, the target question is coherent, and the chosen synthesis method matches the dependency structure.

**What it forbids inferring.**
- “Several signals agree” does not itself imply a combined p-value, stronger independent evidence, or a controlled error rate.
- Rejecting the global null “all component nulls true” does not show that all components are true effects; the rejection may be driven by one component.
- Fisher combination alone does not establish common direction, common mechanism, causality, persistence, out-of-sample performance, or practical significance.
- A dependence-adjustment method is not valid merely because it accepts a correlation matrix; the model for test-statistic dependence and p-value marginals must be credible.

**Apply when.** Multiple valid test results address a predeclared common/global question; multiple independent replications are formally synthesized; or a dependence-aware method is available for the actual dependency structure. When indicators are used narratively without a formal p-value procedure, use “confluence” only as a descriptive label, not a formal significance or evidence-count claim.

**Exclude when.** Component p-values are invalid, selectively reported, based on overlapping data but analyzed as independent, have incompatible hypotheses, directions or targets, or the result being claimed is not the global null tested. Do not apply Fisher’s independent-p assumption when the test statistics/p-values are dependent unless an appropriate corrected calibration is used.

**Synthetic logic example.** If p₁ and p₂ are exact copies of the same valid p-value, plugging both into the independent Fisher formula counts one result twice. The result is not an independent replication and its nominal chi-square calibration is invalid. This is a synthetic logic example only; no performance or market inference is made.

**Counterexample / exclusion boundary.** Several independent, valid tests can each be weak yet jointly reject the all-null global hypothesis under Fisher’s method. That rejection still means “at least one component null is false” under the method’s specified global alternative; it does not establish that every test’s alternative is true. Conversely, a single very small component p-value can drive a Fisher global rejection without any directional agreement among two-sided effects.

**Relationships.** EC-01 supplies the key assumptions for p-value pooling. EC-02 must account for how the constituent tests were selected and reported; a valid combination of selectively chosen tests can still be biased. “Independent evidence” and “combined evidence” are distinct: a combination can be calibrated under modeled dependence, and distinct independent sources can still fail to share a meaningful common hypothesis.

**Alternatives or conflicts.** Fisher is sensitive to multiple small p-values and tests a global null; Stouffer combines z-scores and can use weights, but its dependent version needs an appropriate variance and distribution; Bonferroni provides a dependence-robust bound for some error-control tasks but can be conservative; Brown and related approximations model dependence through moments/covariance, often with a multivariate-normal assumption; permutation/pseudo-replicate nulls can represent dependence more directly but require exchangeability/design validity and computational resources. No method is uniformly best. The JSS authors specifically caution against Strube’s dependent Stouffer method for two-sided tests without further asymptotic conditions.

**Evidence strength.** High for Fisher’s exact independence-based calibration and the global-null interpretation. High that dependence invalidates the naive reference distribution in general. Moderate for the accuracy of a particular dependence correction absent case-specific validation. Cinar and Viechtbauer is a peer-reviewed Journal of Statistical Software methodological article; Li et al. is a peer-reviewed Biostatistics article. No empirical evidence was collected for a domain-specific “confluence” rule.

**Bounded falsifiable test protocol (synthetic logic only; not performed).** Preregister k∈{2,5,10}, a global all-null hypothesis, nominal α=0.05, and a joint Gaussian null model with equicorrelations ρ∈{0,0.5,0.9,1}. For each condition generate 10,000 replicate k-vectors, convert their components to valid two-sided marginal p-values, and compare (a) naive Fisher, (b) a dependence-calibrated Brown-style method using the true model covariance, and (c) a permutation/empirical null generated from the same stipulated joint model. Evaluate empirical type-I error and a 99% binomial interval around 0.05. The expected bounded result is that methods claimed to be calibrated contain nominal rejection rates within their preregistered simulation uncertainty; if naive Fisher falls outside while a dependence-adjusted method remains inside, the example falsifies “naive Fisher is safe under this tested dependence.” This tests logic and calibration under a synthetic model only, not empirical independence, market behavior, or trading edge. The simulated model, seed, interval method, and pass/fail rule must be fixed before execution.

## Cross-concept cautions and unresolved issues

“Independence” may refer to independent raw observations, variables, errors, test statistics, studies, evidence sources, or conditional innovations. Those are different claims. A knowledge-core record should state the exact objects and conditioning set. In time series, serial dependence among observations also affects standard errors and resampling, even if two indicators have weak cross-sectional correlation.

Multiple-testing corrections require a defined family. A family that omits discarded variants or human choices is not a full account of the search. The unseen number of unpublished or informal trials is often unknowable, as noted in the HLZ working-paper discussion; no numerical method can recover omitted history without assumptions.

“Confluence” is an informal practitioner term without a canonical operational definition in the cited statistical literature. Statistical synthesis is narrower and depends on a declared estimand/global null. Combining indicators, p-values, likelihoods, votes, or narratives requires different models; those objects cannot be pooled interchangeably.

The sources do not settle a universal threshold for when an evidence source is “independent enough,” an ideal dependence diagnostic for every high-dimensional/nonlinear/time-series setting, or a universally best p-value combination procedure. These choices remain domain- and design-specific. No reliable empirical study of a project-specific confluence rule was identified or tested; therefore no such result is claimed.

## Source register

Access date for every source below: **2026-12-10 UTC**.

[1] National Institute of Standards and Technology, “Statistically Independent Events.” URL: https://csrc.nist.gov/glossary/term/statistically_independent_events. **Source type:** Government standards glossary referencing NIST SP 800-22 Rev. 1a. **Locator:** Definition, paragraph 1. **Supports:** Event independence and product rule P(A and B)=P(A)P(B). Context note: NIST’s definition is concise and concerns events; it is not an operational method for assessing empirical feature independence.

[2] Cosma Rohilla Shalizi, “Reminder No. 1: Uncorrelated vs. Independent.” URL: https://www.stat.cmu.edu/~cshalizi/uADA/13/reminders/uncorrelated-vs-independent.pdf. **Source type:** University course note (not peer reviewed). **Locator:** pp. 1–2, equations (1)–(7); deterministic-function statement and uniform[−1,1] example on p. 2. **Supports:** Correlation/covariance definition, joint-distribution factorization, independence ⇒ uncorrelated, counterexample to converse, and dependence when one variable is a nonconstant function of the other. Used as a pedagogical formal source, not empirical evidence.

[3] Thomas M. Cover and Joy A. Thomas, *Elements of Information Theory*, 2nd ed., Chapter 2, “Entropy, Relative Entropy, and Mutual Information.” URL (chapter scan hosted by Columbia University): https://sites.stat.columbia.edu/liam/teaching/neurostat-spr11/papers/EM/Cover&Thomas-Ch2.pdf. **Source type:** Textbook chapter. **Locator:** §2.8, Theorem 2.8.1, equation (2.122), and corollary, printed pp. 32–33. **Supports:** Data processing inequality for Markov chain X→Y→Z, I(X;Y)≥I(X;Z), and the deterministic-function corollary. Scope: applies when the Markov-chain condition is met.

[4] Halbert White, “A Reality Check for Data Snooping,” *Econometrica* 68(5), 1097–1126 (2000). URL: https://www.ssc.wisc.edu/~bhansen/718/White2000.pdf. **Source type:** Peer-reviewed econometrics research article (open author/institution-hosted PDF). **Locator:** §1, printed pp. 1097–1100, definition of data snooping and family-level null; §2, printed pp. 1100 onward, setup; Appendix, printed p. 1119, Assumption B and mixing/bootstrapping conditions. **Supports:** Reuse of data for inference/model selection can produce chance-selected winners; the Reality Check tests whether the best model encountered in a declared search has predictive superiority over a benchmark; validity is conditional on assumptions. The procedure is not an all-purpose fix for incomplete search records, leakage, or invalid data.

[5] Campbell R. Harvey, Yan Liu, and Heqing Zhu, “… and the Cross-Section of Expected Returns,” *The Review of Financial Studies* 29(1), 5–68 (2016). URL: https://academic.oup.com/rfs/article/29/1/5/1843824. **Source type:** Peer-reviewed journal article; publisher page/abstract was accessible, full text restricted. **Locator:** Publisher abstract; journal volume/issue/pages listed on the article page. **Supports:** Authors’ claim that conventional significance cutoffs fail to account for extensive factor mining and their reported higher hurdle (t-statistic greater than 3.0) in their asset-pricing research setting. This is a domain-specific author result, not a universal rule.

[6] Campbell R. Harvey, Yan Liu, and Heqing Zhu, “… and the Cross-Section of Expected Returns,” NBER Working Paper 20592 (2014). URL: https://www.nber.org/system/files/working_papers/w20592/w20592.pdf. **Source type:** Working paper, explicitly not peer reviewed by NBER. **Locator:** Abstract and §1, printed pp. 1–2; scope discussion in §2. **Supports:** Working-paper account of the multiple-testing motivation and their caveats: discovery counts are incomplete, unpublished attempts are unobserved, and their recommended threshold is contextual. Used only to identify caveats, not treated as peer-reviewed evidence.

[7] David H. Bailey, Jonathan M. Borwein, Marcos López de Prado, and Qiji Jim Zhu, “The Probability of Backtest Overfitting,” *The Journal of Computational Finance* (published 2016). DOI/publisher record: https://doi.org/10.21314/jcf.2016.322. Open full-text copy: https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf. **Source type:** Peer-reviewed journal article; authors’ open-access full-text repository copy. **Locator:** §2.1, Definitions 2.1–2.2, printed pp. 9–10; §2.2, Algorithm 2.3, printed pp. 10–12; abstract for claims about standard holdout and PBO/CSCV. **Supports:** Formal PBO definition and CSCV method; trial matrix must have synchronized observations and a performance metric estimable on subsets; the authors’ claim that ordinary holdout procedures can be unreliable for investment backtests. PBO estimates selection overfit in its defined framework; it is not a universal performance guarantee.

[8] Ozan Cinar and Wolfgang Viechtbauer, “The poolr Package for Combining Independent and Dependent p Values,” *Journal of Statistical Software* 101(1) (2022). URL: https://www.jstatsoft.org/article/view/v101i01/4240. DOI: https://doi.org/10.18637/jss.v101.i01. **Source type:** Peer-reviewed methodological/software article. **Locator:** §1, printed pp. 2–3, combination goal and dependence risk; §2 and §2.1, printed pp. 3–5, global-null formulation and Fisher’s equation (1); dependence-adjusted Brown/Stouffer discussion, printed pp. 13–16; two-sided Stouffer caveat, printed pp. 14–15; conclusion §6. **Supports:** Independent Fisher calibration and global-null scope; dependence can make Type-I error conservative or liberal; Brown/generalized/permutation alternatives require assumptions; the authors caution against dependent Strube-Stouffer for two-sided tests absent further conditions.

[9] Qizhai Li, Jiyuan Hu, Juan Ding, and Gang Zheng, “Fisher’s method of combining dependent statistics using generalizations of the gamma distribution with applications to genetic pleiotropic associations,” *Biostatistics* 15(2), 284–295 (2014). URL: https://pmc.ncbi.nlm.nih.gov/articles/PMC3944971/. DOI: https://doi.org/10.1093/biostatistics/kxt045. **Source type:** Peer-reviewed research article. **Locator:** §1 and §2, Fisher null distribution under independence versus dependence; §§3.1–3.2, Theorems 3.2 and 3.3; abstract. **Supports:** Under studied dependent distributions, using a simple gamma approximation can inflate Type-I error in extreme tails; more flexible gamma generalizations improve control in the authors’ simulation/application setting. This does not establish that a particular correction is universally adequate.

## Gaps for later project decisions

- Define the evidence unit: raw source, transformed feature, independent sample, test statistic, or study. State conditioning and target explicitly.
- Set a traceable provenance/search ledger before using a correction. Without the full search family, the degree of multiplicity is uncertain.
- Decide whether a future knowledge-core item should be a definitional DRAFT rule or a TESTABLE_HYPOTHESIS tied to specific implementation behavior. No concept here is approved or canonical.
- Specify domain-specific requirements for dependence estimation, time-series resampling, direction-compatible claims, and economic/practical significance. Formal statistical significance alone does not supply them.
- The publisher full text for HLZ was restricted in this retrieval; only the abstract and metadata were directly accessible, with the non-peer-reviewed NBER working-paper version used for caveats. No unverified details from inaccessible journal sections are asserted.
- No empirical tests, market examples, or repository changes were performed.

## References

[1]: https://csrc.nist.gov/glossary/term/statistically_independent_events "Statistically Independent Events"
[2]: https://www.stat.cmu.edu/~cshalizi/uADA/13/reminders/uncorrelated-vs-independent.pdf "Reminder No. 1: Uncorrelated vs. Independent"
[3]: https://sites.stat.columbia.edu/liam/teaching/neurostat-spr11/papers/EM/Cover&Thomas-Ch2.pdf "Elements of Information Theory, Chapter 2"
[4]: https://www.ssc.wisc.edu/~bhansen/718/White2000.pdf "A Reality Check for Data Snooping"
[5]: https://academic.oup.com/rfs/article/29/1/5/1843824 "… and the Cross-Section of Expected Returns"
[6]: https://www.nber.org/system/files/working_papers/w20592/w20592.pdf "… and the Cross-Section of Expected Returns, NBER Working Paper 20592"
[7]: https://doi.org/10.21314/jcf.2016.322 "The Probability of Backtest Overfitting"
[8]: https://www.jstatsoft.org/article/view/v101i01/4240 "The poolr Package for Combining Independent and Dependent p Values"
[9]: https://pmc.ncbi.nlm.nih.gov/articles/PMC3944971/ "Fisher’s method of combining dependent statistics using generalizations of the gamma distribution"
