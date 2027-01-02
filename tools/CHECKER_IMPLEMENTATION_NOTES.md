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

Native wx construction and structural/ID/whitespace tests passed. **Actual Boa
Designer round-trip and a visible interactive Windows run are pending.** The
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
