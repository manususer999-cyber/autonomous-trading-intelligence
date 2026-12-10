# Phase 4 cross-domain evidence map

The successful domain results support a small draft-only core about measurement, information availability, provenance, dependence, and risk. They do not establish a universal trading method or make any proposed definition canonical. Data/API documentation supports feed-specific mechanics; mathematical consequences follow only under their stated inputs; empirical findings remain bounded to their samples and endpoints; practitioner interpretations are not data facts; and proposed protocols below have not been run.

## Evidence lanes and synthesis boundary

The supplied work covers market structure and price action, OHLCV data, volume and order flow, liquidity and microstructure, multi-timeframe analysis, evidence dependence, data quality, and risk/scenario management. These domains converge on a point-in-time chain: define the observation and source, preserve its scope and units, record when a value became available, derive features with fixed rules, and restrict conclusions to what those observations identify.

The claim types should remain explicit in any later project core:

- **Source-defined data mechanics:** field meanings, bar construction, API timestamps, current-bar status, order states, and contract mechanics. These are authoritative only for the named source, API family, product, and version. For example, Binance Spot separates base volume, quote volume, and trade count, while Coinbase Exchange's cited candle endpoint calls its field volume without specifying denomination on that page. [1] [2]
- **Mathematical or statistical consequences:** OHLC is a many-to-one summary of paths; a deterministic transform cannot add information about a target under the stated data-processing setup; aggregation can change statistical properties; and stop-distance arithmetic is not a fill guarantee. These consequences do not supply empirical market performance. [3] [4]
- **Empirical findings:** results apply to the studied sample, definition, period, and outcome. Examples include the CKS best-quote order-flow result in a U.S. equity sample, the BitMEX perpetual study, technical-analysis findings across heterogeneous studies, and historical crypto fragmentation. They do not transfer automatically to another venue, asset, period, or feature. [5] [6]
- **Practitioner or theoretical interpretation:** descriptions such as candle pressure, trend structure, liquidity sweep, or accumulation may motivate questions, but they do not follow from raw OHLCV or anonymous book changes alone. A named theory or model is not itself a universal empirical law.
- **Proposal and test design:** the domain protocols are plans, not results. No historical test, replay, conformance test, synthetic simulation, or live-execution test in the supplied results is reported as run. Synthetic examples demonstrate logic only.

No GitHub changes were made in the supplied domain work. PR #7 is reported as open and unmerged; no PR content is treated as canonical. This cross-domain synthesis likewise proposes no approval or status change.

## Shared measurement, provenance, and risk principles

**Define the measurement before naming the pattern.** A pivot depends on its comparison window or reversal threshold, tie rule, bar construction, and confirmation time. HH/HL/LH/LL labels then describe comparisons between confirmed pivots; prediction is a separate hypothesis. OHLCV fields require source-specific definitions for eligible observations, interval boundaries, volume units, and completion state. Order-book depth needs venue, side, units, timestamp, level/band, and valid feed reconstruction. These are compatible principles, not one universal market-data standard. [1] [2] [7]

**Record reference time and knowledge time separately.** A timestamp for the period an observation describes is not necessarily its publication, receipt, indexing, or processing time. A value revised later cannot be backdated into an earlier as-of view. A pivot's extremum time is distinct from its confirmation/availability time; a higher-timeframe final value is unavailable until its documented close; and a delayed event can enter a later replay after its event-time window. [8] [9]

**Treat aggregates as lossy and preserve what they do not identify.** OHLC does not generally determine which extreme happened first or a complete intrabar path. Total volume does not identify aggressor side or position opening/closing. A displayed book snapshot does not guarantee executable quantity, and a level decrease does not uniquely identify executions, cancellations, or motive. Higher-timeframe OHLC derived from lower bars is a summary of shared observations, not an independent sample. [2] [3] [7]

**Keep units, scope, and provenance attached to values.** Base quantity, quote notional, contract count, trade count, and signed execution flow are distinct quantities. CVD requires a specified side source, unit, venue coverage, aggregation, and reset. OHLCV bars and order books are venue/product/feed specific; fragmented historical markets do not imply present-day routed arbitrage. Preserve source/version, query parameters, expected coverage, missingness reason or unknown state, raw inputs, transformation, code/configuration, and output identity when reproducibility matters. [1] [7] [8]

**Do not count transformations or chart panes as independent evidence.** Independence is a joint-distribution claim; low correlation or distinct labels alone do not establish it. Reusing data to select among variants creates selection risk. A formal p-value combination requires valid component tests and calibration for their dependence. Even a valid global-null rejection does not show every component works, shares a direction, or produces a tradable result. Multiple timeframes built from one series likewise do not constitute independent confirmations. [10] [11]

**Separate description, forecast, causation, and executable outcome.** A confirmed pivot or OBV recurrence can be defined descriptively without forecasting. A conditional statistical association is not causal identification. A static book walk is not an actual fill. A planned stop loss is not a guaranteed loss bound; stop-market execution can be worse than trigger and stop-limit orders may not fill. A score for a forecast is not net trading profitability. Each stronger claim needs a target, horizon, availability rule, comparator, uncertainty method, costs, and execution assumptions suited to that claim. [5] [12]

## Relationship map

- **Raw observations → bars → pivots → structure labels:** feed and bar conventions determine the observations; the pivot rule determines selected extrema and confirmation times; only then can pairwise HH/HL/LH/LL labels be computed. Changing resolution, thresholds, ties, or source conventions can change the labels.
- **OHLCV → indicators:** OBV signs total interval volume by close-to-close change. It is not aggressor-side flow. CVD needs signed executions. Book-event OFI may include limit-order additions and cancellations, so it is a different object again. One cannot substitute these measures without changing the claim. [1] [5]
- **Bars → timeframes → availability:** higher bars are derived from nested lower observations under compatible boundaries. Aggregation may lose path detail and alter statistical properties; final higher-timeframe values must not appear before their availability. Path-information loss and lookahead are separate failure modes. [3] [4]
- **Book state → event attribution → execution cost:** valid sequence reconstruction supports a displayed-state statement. Synchronized trades or lifecycle events may support event attribution. Actual fills support realized cost. None alone establishes participant intent, and historical impact estimates do not become venue-independent constants. [7]
- **Features/tests → evidence synthesis:** shared inputs induce dependence risks; search induces selection risk; combination methods address a stated global hypothesis only when calibrated. These controls are complementary, not substitutes.
- **Risk rule → order instruction → realized loss:** planned size depends on a modeled exit and instrument mechanics. The order's trigger and post-trigger behavior depend on provider rules. Actual fill and portfolio loss require execution/position records and may differ from planned arithmetic. Forecast quality remains a separate evaluation.

## Genuine tensions and boundaries

1. **Different bar feeds have different empty-interval and finality rules.** Coinbase Exchange and Databento omit some no-trade intervals; Kraken REST documents a current, uncommitted row and its handling differs from Kraken downloadable OHLCVT; Binance supplies an explicit WebSocket closed flag. These are provider-specific contracts, not evidence that one source's behavior is erroneous or a universal standard. A missing bar must stay distinct from zero until the endpoint's semantics resolve it. [1] [2]
2. **Liquidity has no single metric-free scalar.** Spread, visible depth, refresh, fill probability, realized execution cost, and market impact answer different questions. The CKS results, crypto perpetual results, Kyle model, CME futures examples, and historical fragmentation studies concern different settings. They are not directly contradictory estimates of one common parameter and do not establish a current crypto-wide measure. [5] [7]
3. **Technical-analysis evidence is mixed and definitions differ.** Studies of other chart patterns, support/resistance, order clustering, or broader technical rules do not directly validate the proposed pairwise HH/HL definition. Some conditional information findings are not equivalent to excess returns or after-cost profitability. [6]
4. **Aggregation and sampling claims have conditional scope.** Deterministic nested OHLC construction is not independence. Classical aliasing theory applies under equispaced sampling and signal assumptions; it is not a blanket theorem about nonlinear OHLC bars or irregular event streams. Tiao's conditional aggregation result also blocks the simplistic claim that finer data always forecast better. [3] [4]
5. **Missingness and survivor effects do not have one universal direction.** MCAR/MAR/MNAR are assumptions about observation processes; MAR and MNAR generally cannot be distinguished from observed values alone. Mutual-fund survivor studies report effects dependent on population, survival rule, and statistic; they do not quantify crypto survivor bias. Changed-only APIs also make absence meaningful only relative to endpoint contracts. [8]
6. **Risk controls do not eliminate execution uncertainty.** Planned stop arithmetic is deterministic only under its assumed exit. Stop-market, stop-limit, venue trigger references, liquidity, gaps, and outages create different outcomes. U.S. securities rules and CME futures findings are not crypto-wide order standards. No universal percentage budget or guaranteed-stop claim follows from the supplied sources. [12]
7. **Dependence, selection, and combination are separate inferential problems.** Feature dependence does not remove the need to account for a search; selection correction does not make invalid component p-values valid; and dependence-adjusted combination still tests only its stated global null. [10] [11]

## Minimal draft-only concept core

The following eight rules are a compact candidate core for later review. They are not approved standards.

1. **Declare the observation contract.** Name source/API family, instrument/product, price basis, interval/session boundaries, eligible event set, units, revisions, missing-interval behavior, and bar/book completion semantics. Mark unavailable fields unresolved rather than infer them.
2. **Preserve availability and lineage.** Separate observation/reference time from source event, publication, receipt, indexing, processing, pivot confirmation, and forecast-decision times where available. Retain versions and enough input/query/transformation/code metadata to reproduce an as-of result.
3. **Make derived labels rule-dependent and descriptive by default.** Freeze pivot and tie rules before using pivots. Timestamp both extremum and confirmation. Compute structural labels only from confirmed pivots, and define predictive claims separately.
4. **Respect information loss.** Do not infer intrabar order from OHLC, signed flow from unsigned volume/OBV, actual execution from displayed depth, or motive from anonymous book changes. State ambiguity or obtain appropriately finer evidence.
5. **Type every flow/depth/risk measure.** Preserve asset denomination, contract units, side classifier, venue scope, level/time, reset, multiplier, benchmark, and cost convention. Do not silently equate base volume, quote notional, trade count, CVD, OBV, OFI, spread, or impact.
6. **Treat missingness and dependence as properties of the evidence process.** Record the target universe and coverage; do not silently zero-fill or survivor-filter. Trace shared raw inputs and transformations. Neither different indicators nor multiple timeframes earn an independence label by appearance.
7. **Separate evidence endpoints.** Name whether a statement is a data definition, mathematical implication, empirical association, causal claim, forecast, execution estimate, or realized trading result. Do not promote one endpoint to another without additional evidence.
8. **Freeze and evaluate stronger claims.** Before predictive or trading tests, preregister target, horizon, information cutoff, feature/rule, comparator, sample split, primary metric, uncertainty method, search family, missing-data policy, fees/slippage, and fill assumptions. Report failed tests and protocol deviations. Stress scenarios remain scenarios unless separately issued as probabilistic forecasts.

## Test matrix

Every test below is proposed, not executed. A positive applicability result supports only the defined data or logic claim. It does not establish market edge unless the test explicitly measures a predeclared out-of-sample endpoint.

| Domain and claim | Positive applicability | Negative applicability or exclusion | Proposed check and inferential ceiling |
|---|---|---|---|
| **Price pivots and structure** | Fixed source/bars, pivot rule, tie policy, confirmation time; use labels descriptively. | Unconfirmed right-window pivots, changing data conventions, or claims of trend continuation from labels alone. | Synthetic unit tests for unique/tied extrema, truncation and sequential availability; assert no early label. Logic only. Separately preregister a point-in-time forecast test before predictive interpretation. |
| **OHLCV construction and path claims** | Documented eligible observations, interval grid, completion and volume semantics; OHLC-only predicates. | First-touch/order claims, incompatible vendor bars, or undocumented volume denomination. | Rebuild bars from source trades or compatible child bars; validate fields and flag dual-trigger ambiguous bars. Conformance only; no path or trading inference beyond the observed data. |
| **Volume, OBV, CVD and OFI** | OBV with stated recurrence/seed; CVD with signed executions and defined unit/reset; OFI with declared book events. | Raw volume for buyer/seller intent; OBV as aggressor data; unsigned OHLCV as CVD; one venue as consolidated flow. | Reconcile documented fields against constituent trades; hand-audit side signs; contrast synthetic streams with same OHLCV and opposite signs. Measurement validity only; forecast efficacy needs separate holdout. |
| **Book liquidity and execution** | Sequence-valid, timestamped venue-local book for displayed spread/depth; synchronized actual fills for realized cost. | Stale/truncated snapshots for executable size; price-level change alone for cancellation, stop cascade, spoofing, or motive. | Reconstruct valid sequences, test gap recovery and snapshot agreement; compare modeled fills to actual fills only with synchronized records. Validates feed/model bounds, not causal intent. |
| **Multi-timeframe and temporal aggregation** | Nested intervals, common source/boundaries, closed higher bars available at decision time. | Treating panes or nested bars as independent confirmations; using final HTF values before close; blanket Nyquist claims on OHLC. | Reaggregate lower bars; replay availability chronologically; compare predeclared HTF feature to LTF-only baseline on untouched chronology. Construction/timing checks first; incremental forecasting only for tested sample. |
| **Dependence, search and confluence** | Declared evidence units and test family; justified dependence model or valid calibration; fully frozen confirmation data. | Independence inferred from names/low correlation; repeated holdout tuning; naive Fisher on dependent tests. | Trace duplicates/provenance, apply prespecified time-series-appropriate dependence and family controls, then assess a bounded untouched sample. Non-rejection does not prove independence; global rejection does not prove all components. |
| **Missingness, provenance and replay** | Expected universe/grid and endpoint semantics recorded; raw versions and clocks retained; bounded replay from frozen inputs. | Absence treated as zero without source basis; current revisions used for past as-of; clock syntax equated with clock accuracy. | Assign supported missingness reason or unknown; compare historical versions at cutoffs; replay a captured window twice. Validates only that source/configuration/window. |
| **Risk and scenarios** | Named instrument, multiplier, modeled exit, costs, stop order semantics, target/horizon, baseline and forecast scoring. | Planned stop amount called maximum loss; subjective branches called calibrated forecasts; forecast score called profitability. | Synthetic sizing arithmetic, venue test environment for documented order states, and separate frozen forecast/after-cost execution evaluation. Each supports its own endpoint only. |

## Gaps and failed-domain record

The supplied input reports `failures: []`; no failed domain agents were reported. That is distinct from the substantive gaps recorded below.

The project has not specified a canonical venue/source universe, price basis, bar construction and boundary policy, pivot parameters, tie handling, session/gap behavior, volume typing across all APIs, or provider/indexer availability and revision contracts. There is no direct evaluation of the exact proposed HH/HL labels, no cross-venue CVD standard, no current crypto-wide liquidity measure, and no universal stop/sweep taxonomy. Project-specific coverage, historical membership, clock uncertainty, replay retention, risk budget, execution costs, and sample sizes remain unsettled.

The supplied studies also have explicit transfer limits: the technical-analysis studies use different patterns and outcomes; OFI evidence is sample-specific; Lee–Ready concerns a historical equity setting; fragmentation evidence uses historical samples; CFTC stop evidence covers selected CME futures; SEC/FINRA order definitions are U.S. securities-specific; and missing-data/survivorship findings are not crypto-wide estimates. The proposed protocols are designs only. No new research was added for this synthesis.

## Domain notes supplied as input

- [Market structure and price action](01_market_structure.md)
- [OHLCV data capabilities and limitations](02_ohlcv_data.md)
- [Volume, OBV, CVD, and order flow](03_volume_obv_cvd.md)
- [Liquidity and market microstructure](04_liquidity_microstructure.md)
- [Multi-timeframe analysis](05_multi_timeframe.md)
- [Evidence independence and confluence](06_evidence_independence.md)
- [Data quality, missing data, and delays](07_data_quality.md)
- [Risk, invalidation, and scenario management](08_risk_scenarios.md)

## References

[1]: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market "Market — Binance Spot REST API"
[2]: https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles "Get product candles — Coinbase Exchange API"
[3]: https://www.engineeringletters.com/issues_v34/issue_11/EL_34_11_40.pdf "A Deterministic Vectorized Macro–Micro Framework for Tick-Validated Backtesting of Opening Range Breakout Strategies"
[4]: https://www.tradingview.com/pine-script-docs/concepts/other-timeframes-and-data/ "Concepts / Other timeframes and data"
[5]: https://academic.oup.com/jfec/article/12/1/47/816163 "The Price Impact of Order Book Events"
[6]: https://doi.org/10.1111/j.1467-6419.2007.00519.x "What Do We Know About the Profitability of Technical Analysis?"
[7]: https://docs.cdp.coinbase.com/prime/websocket-feed/l2-data "Coinbase Prime WebSocket Feed: Level 2 Order Book"
[8]: https://fred.stlouisfed.org/docs/api/fred/series_observations.html "St. Louis Fed Web Services: fred/series/observations"
[9]: https://www.w3.org/TR/prov-dm/ "PROV-DM: The PROV Data Model"
[10]: https://www.stat.cmu.edu/~cshalizi/uADA/13/reminders/uncorrelated-vs-independent.pdf "Reminder No. 1: Uncorrelated vs. Independent"
[11]: https://www.jstatsoft.org/article/view/v101i01/4240 "The poolr Package for Combining Independent and Dependent p Values"
[12]: https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-15 "Stop, Stop-Limit, and Trailing Stop Orders – Investor Bulletin"
