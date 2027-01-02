# Checker implementation and verification — 1 January 2027

Implemented locally on `clean_dev_rjs`, following stages A–E of
`VISUAL_PHASING_CHECKER_CODEX_PLAN.md`. The plan was the only untracked file at
the initial audit and is retained. No commit or push was made. The generator GUI,
active VP configuration, matcher, recombination model and process-control helper
were not changed.

## Stages

- **A — baseline:** inspected the parser, result structures, correction families,
  fill planner, cousin adapter, process helpers and Boa-generated source conventions.
  Baseline: **301 passed, 1 skipped**.
- **B — report first:** structured producer metadata; five priority sections;
  factual anchors separated; report-only conservative suggestions; natural location
  sorting, grouped blanks, presentation filtering and retained raw audit results.
  **48 focused tests passed before GUI development.** The old Markdown/text audit
  renderings remain explicitly available. A synthetic example is tracked in
  `tests/fixtures/checker_priority_example.md`.
- **C — shared options:** real parser/defaults, validation, data-only JSON profiles,
  config-only evidence mode, absolute paths, alias checks and non-overwriting
  outputs. **43 option/profile and report regression tests passed.**
- **D — GUI:** static Boa frame, notebook, menu/sizer collections and unique IDs;
  ordinary methods/headless controller own validation and runtime behavior.
  Existing `RunLog` and `stop_process_tree` are reused. Tests cover native wx
  construction, real CLI runs, exit status 1 as findings, cancellation, stale
  callbacks and source immutability. The long advanced layout page scrolls.
- **E — validation:** final complete pytest suite **343 passed, 1 skipped** using a
  separate writable `local-output/` basetemp and disabled pytest cache. The existing
  skip at `tests/test_rp_priors.py` requires `VP_BHERER_TEST_RAW` and
  `VP_BHERER_EUR_MAP`; it is independent of the ordinary original-DNA integration
  check below. Pyright checks all **71 Python files with zero errors and zero
  warnings**, with basic checking enabled. Native wx layout/scrolling and the
  template's CRLF line endings were also checked.

Complete suite command:

```cmd
python -m pytest -q tests -rs --basetemp=local-output/checker-release-suite-20270101 -p no:cacheprovider
```

The existing `.pytest_cache` cannot be accessed by this environment. No cache
ownership or unrelated files were changed. Test logs and private integration
artifacts remain under ignored `local-output/`, not in the tracked example.

## Local workbook integration

Used the locally available `siblings 6.xlsx` with all 22 autosomes:

| Run | Result |
|---|---|
| Workbook-only, report-only | Completed with findings, exit 1; prioritized report produced |
| Default refined-copy analysis | Completed with findings, exit 1; separate valid XLSX produced |
| Original DNA via existing VP config/adapter | Completed with findings, exit 1; prioritized report produced |

The source SHA-256 is unchanged. No fills were permitted for this input, so its
refined copy is byte-for-byte identical: zero changed ZIP members, with images,
styles, populated cells, RP cells and all other members preserved. Synthetic
fixtures separately verify real permitted fills and unchanged populated/RP cells.
The raw-DNA integration is materially slower than workbook-only analysis because
it uses the existing SNP checks and hypothesis evaluation.

A validation receipt is under
`local-output/checker-actual-20270101-154024/validation.json`. A final workbook-only
report is under `local-output/checker-workbook-final.md`. These are private
local artifacts, not test fixtures or proposed source-control additions.

## Remaining manual verification

Native wx construction and structural/ID/whitespace tests passed. The user
confirmed the original frame works in Designer. **The new comparison checkbox
needs another Boa Designer round-trip; a visible interactive Windows run remains
manual.** The
precise steps are in [the user guide](visual_phasing_checker.md#profiles-and-maintenance):
open all five pages in the user's patched Boa Designer; save unchanged and inspect
the diff; make/save one harmless control edit; run the frame; then verify live
Run/Stop/close, profile and result-opening actions. Also open the refined workbook
in Excel/Calc to visually verify images, styles and RP positions. A native wx
construction smoke test does not establish designer compatibility or Excel display
correctness.

Launch from the repository root:

```cmd
python VP_Checker_GUI.py
```

## Changed files

| Files | Change |
|---|---|
| `tools/visual_phasing_checker.py`, `tools/workbook_refinement.py` | Structured report evidence, planning/write separation, shared CLI grammar, safe publication and clearer fill diagnostics; inference algorithms retained |
| `tools/checker_report.py` | Pure prioritized presentation, action grouping and hypothesis filtering |
| `tools/checker_options.py` | Shared defaults, validation, argv and versioned profiles |
| `tools/checker_comparison.py`, `tests/test_checker_comparison.py` | Hard-anchor chromosome export plans, aligned XLSX tabs, metrics and preservation/publication tests |
| `VP_Checker_GUI.py`, `VP_Checker_Controller.py` | Static Boa frame and reusable headless lifecycle |
| `tests/test_checker_report.py`, `tests/test_checker_options.py`, `tests/test_checker_controller.py`, `tests/test_checker_gui.py` | New regression, option, lifecycle, source-structure and native wx tests |
| `tests/test_correction_hypotheses.py` | Existing legacy-summary assertions explicitly select the retained legacy renderer |
| `tests/fixtures/checker_priority_example.md` | Synthetic example report; no private workbook/genotype data |
| `README.md`, `tools/visual_phasing_checker.md`, this file | Launch, report/API/profile behavior, validation and manual verification |
| `.gitignore` | Ignore personal checker profiles |

Suggested commit message, when requested:

```text
feat: prioritize checker reports and add Boa-compatible checker GUI
```

## Optional chromosome comparison exports (2 January 2027)

`--comparison-workbooks` / the Operation checkbox plans a separate constrained
search with `CorrectionHypothesisEvaluator.evaluate(..., lock_anchors=True)`.
The default diagnostic search retains its prior behavior. Both constant-state
families and every internal DP state exclude black-anchor changes. Rendering and
publication live in `tools/checker_comparison.py`; `CheckResult.comparison_sheets`
is data-only until explicit publication. Profiles share the CLI flag/default.
The existing process-control and RunLog algorithms are unchanged.

Each readable autosome gets a current matrix and local alternatives, including
worse-scoring comparisons, on an identical schematic display grid with metrics
below. There is no added global phasing algorithm. Unsafe layout/palette/text or
unavailable mapping yields a current-only file with reasons. A fresh export
directory and final run-ID manifest prevent previous/partial outputs being
advertised by the GUI. Source inputs, refined-copy policy and RP labels remain
unchanged. The original hand-produced Chr7 comparison remains separate in
`local-output`; production exports do not depend on those scratch scripts.

Validation for this addition: **350 passed, 1 skipped** using
`python -m pytest -q tests -rs -p no:cacheprovider
--basetemp=local-output/pytest-chromosome-comparisons-suite`. The existing private
Bhérer raw/map regression is the skip. Pyright: **73 files, 0 errors, 0 warnings**.
The native wx smoke and static Boa ID/generated-method checks passed; the added
control's manual Designer save/reopen remains outstanding.

The original-DNA/report-only CLI integration generated **22 valid chromosome
workbooks**. Serialized files were reopened and checked for identical matrix
dimensions/typography and preservation of every listed black anchor. Chr7 has
28 alternative tabs and 34 locked anchors, matching the prior bespoke review.
The source SHA-256 remains unchanged. Findings returned the expected exit 1;
there was no processing failure. Private outputs and the validation receipt are
under `local-output/comparison-live-validation/`, including `validation.json`.

Comparison display now retains score increases up to +5 over each block's H0,
or +2 across a chromosome when any candidate has a negative increase. All
improvements and ties remain visible. Filtering precedes display-grid creation;
the full planned search and normal reports are unchanged. The Read me sheet
records the threshold and hidden count. Cutoff boundaries, cross-block H0
baselines and actual tab/index omission have regression coverage. Applying this
policy to the prior Chr7 export retains 4 alternatives and hides 24; the original
unfiltered workbook is preserved.
