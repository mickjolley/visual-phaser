# Changelog

## 1.4.0-dev — local development fork

- Keep upstream entry point, configuration names, GUI adapter and GPL attribution.
- Separate ingestion, IBS evidence, project transactions, physical axes, interval
  rendering, workbook backends and orchestration into testable modules.
- Reject conflicting duplicates, ambiguous files/samples and assembly disagreement;
  normalize missing calls without treating them as observed matches.
- Preserve raw IBS and repair logs; fix general disjoint diploid classification,
  symmetric repair flanks, clustered mismatch endpoints and full-precision maps.
- Use fixed GRCh37 axes and genomic candidate intervals rather than raster votes;
  preserve close candidates, ties and uncertain alternative siblings.
- Replace SCALE_FACTOR layout with COM point measurement and owned RP-column tiles.
  Explicit offline generation is unverified. Reject unreliable legacy migration.
- Stage outputs with backups and rollback; never resave existing workbooks through
  openpyxl; never delete unrelated PNGs. Repeated cousin imports reuse track IDs.
- Keep per-run cousin exports, cumulative manifest and explicit empty outputs.
- Add synthetic truth/regression tests, CLI smoke tests, CI and opt-in actual Excel
  integration runner. Excel 2010/2024 support remains uncertified.

Original functionality restoration: default to upstream classifier, repair and
scanner; select RPs from filtered HIR/FIR bar transitions with original resolution
and tolerance controls. Display one kit assignment per RP above the manual rows;
retain pair votes and tied-choice audit on VP Candidates. Preserve subthreshold
segment evidence in diagnostics without creating automatic columns.

Remove the Excel COM requirement: offline cousin append and realignment now
update only owned XLSX content and preserve unrelated package parts, manual
cells and user drawings. Offline is the default; pywin32 is an optional Excel
dependency in requirements-excel.txt. Add synthetic preservation/rollback tests
and an actual LibreOffice round-trip integration test.

Fix experimental scanning: UNKNOWN calls are ignored without adding support,
splitting segments or resolving pending mismatches. Restore orange/blue/black
segment colors with grey reserved for missing coverage; keep SNP-state colors.
Original RP selection is unchanged.

Repair two nearby conflicts that block each other's FIR flank checks in the
experimental preset. Require exactly two conflicts within one flank window,
full original informative FIR flanks outside the pair, and a total span within
MM_DIST. Retain raw calls and audit each inferred correction. UNKNOWN stays
unchanged and does not count as flank support. Legacy behavior remains unchanged.

Experimental HIR scanning now clears a pending conflict after more than
HIR_SNP_MIN informative matching observations establish recovery. This prevents
a later conflict from erasing a long supported interval.

Per user instruction, decouple display RESOLUTION from RP selection entirely:
detect transitions at genomic marker positions without plot-bin rounding, and
use ARP_TOLERANCE in physical kb. Set ARP_TOLERANCE = 250 as selected by the user;
align all three config copies to RESOLUTION = 5. Each event votes in one physical
group, and tied kit assignments remain unresolved. Legacy genetics remain the
default; physical RP selection applies to both presets in the Python entry point.
Explicit historical bins mode is retained for pinned regression and inspection.

Make the root VP_configV1.py the development source of truth. Source entry points
default to the root config rather than a working-directory copy; frozen apps use
the editable config next to their executable. Explicit custom configs still work.
Generate labeled release defaults through a shared staging tool from both build
entry points, and refresh the two existing packaging copies. Update stale build
entry paths to the current processor. Executables are not rebuilt by this change.
