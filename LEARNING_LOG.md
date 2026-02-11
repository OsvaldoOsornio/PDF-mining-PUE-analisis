
Iteration: Line-tolerant token ordering
What stayed the same: token JSON schema, grouping rules, and output locations.
What improved: token-to-text reconstruction now clusters tokens into lines using a y-tolerance (derived from median token height), reducing ordering errors.
What we did not change: Stage 2 extraction logic and Stage 2.2 grouping criteria.



Iteration: Coordinate-based token filtering strategy
What stayed the same: per-page token JSON schema and grouping rule.
What improved: established page-safe filtering (y-band / cutoff) and clarified coordinate invariants across grouping.
What we did not change: OCR extraction and Stage 2.2 grouping implementation.



Iteration: Stage 2.2 grouping with y-range exclusion
What stayed the same: trigger-regex grouping behavior and file outputs.
What improved: grouping ignores header/footer token regions using y cutoffs, reducing false trigger detection and ordering noise.
What we did not change: OCR/token extraction and Stage 3 parsing.



Iteration: Unify trigger text reconstruction with line-tolerant ordering
What stayed the same: tolerance algorithm and grouping rule.
What improved: trigger detection now uses the same line-aware token reconstruction as previews, eliminating “weird regrouping” caused by naive y/x sorting.
What we did not change: Stage 2 extraction and JSON schema.



Iteration: Stage 3 section extraction via trigger windows (token-based)
What stayed the same: Stage 2 token JSON and Stage 2.2 grouping outputs.
What improved: Stage 3 can extract section amounts (materiales/MO/etc.) by detecting section triggers and selecting the last non-% numeric token within each section window; supports multiple profiles.
What we did not change: No cross-page coordinate stitching; no OCR recropping; no export schema changes beyond adding trace fields.



Iteration: Stage 3 section box extraction (trigger-based)
What stayed the same: Stage 2 token JSON, grouping outputs, and existing Stage 3 parsers.
What improved: Added a token/line-based extractor that detects section triggers (including multi-token phrases) and emits per-section page spans (x0/x1/y0/y1) ending at the next trigger or “costo directo.”
What we did not change: No numeric amount extraction or cleaning; no page stitching; no pipeline runner changes beyond an isolated test script.



Iteration: Stage 3 box QA output
What stayed the same: box extraction algorithm and outputs.
What improved: added readable span printout to validate y/x boundaries quickly before numeric extraction.
What we did not change: no numeric parsing or cleaning.



Iteration: Stage 3 numeric extraction from section spans
What stayed the same: span detection and trigger logic.
What improved: extracted per-section numeric values using “last non-% numeric token” within each span; added QA trace of candidates and chosen token.
What we did not change: no special-case handling of repeated triggers beyond the heuristic; no export integration yet.



Iteration: Fix Stage3 test runner wiring for boxes→values
What stayed the same: box and value extraction logic.
What improved: run_one now produces .values.json deterministically without duplicate calls or placeholder code.
What we did not change: profiles and parsing heuristics.



Iteration: Integrate token-based Stage 3 into runner
What stayed the same: existing TXT parsing runner and profiles; Stage 2 outputs.
What improved: added a parallel runner path that reads grouped token JSON and returns a DataFrame of section values; optional debug JSON output.
What we did not change: no extraction of costo_directo/precio_unitario/unidad yet—only used “costo directo” as stop condition.



Iteration: Pipeline integrates token-based Stage 3 into Stage 4 export
What stayed the same: existing pipeline stages, TXT-based Stage 3, and Stage 2 grouping.
What improved: added an opt-in Stage 3 (tokens) path that produces a DataFrame compatible with Stage 4 export, plus coverage logging for QA.
What we did not change: no extraction for costo_directo/precio_unitario/unidad; no changes to existing known-good run path.



Iteration: Stage 4 export uses token-based Stage 3 DataFrame
What stayed the same: Stage 4 export block and existing TXT Stage 3 path.
What improved: pipeline can optionally run token-based Stage 3 and pass its DataFrame into Stage 4 export; added coverage logging prior to export.
What we did not change: no parsing for costo_directo/precio_unitario/unidad yet.



Log entry (LEARNING_LOG.md)

Iteration: Flatten header fields in token runner
What stayed the same: TXT-based runner and section extraction.
What improved: token-based runner now outputs costo_directo and precio_unitario as DataFrame columns for Stage 4 export.
What we did not change: no unidad extraction; no changes to existing TXT profiles.



Iteration: Fix duplicate row append in batch_parse_apu_tokens
What stayed the same: extraction logic and outputs.
What improved: ensured exactly one DataFrame row per APU by removing duplicate flatten/append block; header fields now appear on the same row as section values.
What we did not change: no unit extraction; no Stage 4 changes.



Iteration: Define Stage 3 QA checks for CD sum and PU consistency
What stayed the same: token extraction for sections, costo_directo, precio_unitario.
What improved: added a post-extraction validation spec—component sum must match costo_directo within tolerance; precio_unitario must match scaled costo_directo within tolerance using a baseline factor.
What we did not change: no code changes yet; unidad extraction remains deferred.



Iteration: Stage 3.1 QA spec (absolute tolerance)
What stayed the same: extraction of sections, costo_directo, precio_unitario.
What improved: defined Stage 3.1 QA rules—(1) component sum matches costo_directo within ±0.02 with missing components treated as 0; (2) precio_unitario consistency check using a contract factor derived from the first 10 valid rows, enforcing ±0.02 tolerance; mandatory CD/PU enforced with explicit fail reasons.
What we did not change: no unit extraction; no extraction logic changes; no code changes yet.



Iteration: Add Stage 3.1 QA (absolute tolerance)
What stayed the same: token extraction for sections, costo_directo, precio_unitario; Stage 4 exporter unchanged.
What improved: added post-extraction QA—component sum vs costo_directo within ±0.02 and precio_unitario consistency vs costo_directo using median factor from first 10 valid rows; missing components treated as 0; explicit fail reasons and rollup pass_all.
What we did not change: unidad extraction deferred; no changes to Stage 2/grouping or Stage 3 extraction logic.



Iteration: Move Stage 3.1 QA summary printing into QA function
What stayed the same: QA computations and tolerances; pipeline flow.
What improved: pipeline is cleaner; Stage 3.1 QA owns its own observability output and prints a single contract-level summary once.
What we did not change: no changes to extraction or export.



Iteration: Gate Stage 2.1 grouping modes (TXT vs TOKENS)
What stayed the same: legacy TXT grouping remains available; downstream stages unchanged.
What improved: introduced a single dispatcher and mutual exclusion so only one grouping mode runs; standardized grouped output folder to prevent path mismatches.
What we did not change: no deletions; no extraction/QA logic changes.


Iteration: Wire Stage 3.1 QA into pipeline between Stage 3 and Stage 4
What stayed the same: Stage 3 token parsing and Stage 4 export.
What improved: QA now prints pass_all and CD/PU missing rates and exports QA columns to Excel.
What we did not change: no extraction logic changes; no exporter changes.



