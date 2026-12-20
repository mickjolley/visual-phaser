# V1.3.3 — experimental RP evidence revision

Run `Visual_Phaser.V1.3.3.py` with the existing configuration format. The GUI
automatically selects the highest engine filename. The previous V1.3.2 engine
is retained. Configuration defaults remain `RP_SET_RULES = 'legacy'` and
`UNKNOWN_SNPS = 'legacy'`.

## Changes

- `RP_SET_RULES = 'improved'` now runs the shared chromosome-wide workflow in
  `vp_rp_pipeline.py` from the normal GUI/CLI path. Local rules below propose
  candidate positions; final positions and assignments come from the global
  search, including uncertain NIR/HIR midpoint and FIR provenance/density
  reviews. Lower graphic bands follow that selected path and serialized PNGs
  are checked jointly before saving. Final paths and rendered audits are in
  `chromosome_inferences` and `rendered_inheritance_audits` in the RP JSON.
  Assignment comments preserve ambiguity and midpoint bounds. FIR table
  comments distinguish raw support and repair dependence. Legacy selection,
  X, cousin append, and the underlying repair/scanner are preserved.

- Upper SNP tracks aggregate observed markers into physical/cM pixel bins,
  with crimson priority. Short opposite-homozygous runs no longer disappear
  between pixel-center samples. One red pixel may represent a single SNP; it
  does not establish an entire NIR interval or crossover.
- The V1.3.3 improved selector uses genomic HIR/FIR endpoints and observed
  mismatch-cluster intervals instead of display-binned segment transitions.
  `RESOLUTION` controls the image rather than which short intervals reach the
  RP selector. Candidate mismatch intervals use the scanner's existing
  `MM_DIST` and require at least two distinct opposite-homozygous positions.
- In candidate construction, accepted FIR endpoints remain anchors. Mismatch clusters cannot overwrite
  intervening accepted FIR evidence. A short HIR excursion between FIR flanks
  can be reconciled only when independent positive FIR paths through other
  siblings support identity throughout the excursion. NIR and unknown evidence
  are not overwritten by that rule.
- Missing coverage alone creates no RP candidate. Different known states on
  opposite sides of a coverage gap retain a candidate with its observed bounds.
- Diagnostics identify genomic evidence, candidate mismatch intervals,
  provisional assignments and unresolved inheritance conflicts. Underlying
  HIR/FIR scanner results and saved segment tables are unchanged by RP analysis.

Joint quality review is isolated in `vp_rp_quality.py`. It now checks every
autosomal pair-evidence interval and adjacent joint-state transition and records
conflicting, ambiguous and coverage-limited observations in the decisions JSON.
These diagnostics flag conflicts; they do not guarantee that all displayed
segment calls are correct or overwrite conflicting raw bands.

Two additional provisional filters address reviewed returning excursions:

- A returning NIR excursion requires more evidence than two shared mismatch
  loci among over 99% non-mismatching observed calls. Suppression also requires
  identical valid outer states, inverse transitions in the same comparisons,
  one common crossover sibling, adequate local SNP support and a span within
  ARP_TOLERANCE. Multiple pair comparisons at the same two loci do not count as
  independent confirmation. The red SNP evidence remains visible.
- A FIR island within 10% of FIR_CUTOFF in unrounded mapped length can be treated
  as a marginal excursion only for a specific three-event pattern with valid
  joint flanks, an intervening invalid joint state, a unique net sibling event,
  complete map coverage and no intervening independent RP. The invalid interval
  must span no more than twice FIR_CUTOFF in cM. The reported FIR endpoint is
  retained as the net event coordinate, while both discarded event explanations
  remain in diagnostics. Stronger FIR calls and incomplete evidence are retained.

Those numeric quality limits are provisional calibration choices, not biological
laws or established accuracy guarantees. They do not introduce chromosome- or
kit-specific selection rules.

New evidence code is isolated in `vp_rp_evidence.py`. The legacy RP selector
remains in its existing branch. SNP graphics use the restored evidence-preserving
aggregation in both modes. Shared RP quality handling accepts exact segment
endpoints and ignores UNKNOWN as contradicting evidence within an otherwise
supported FIR flank.

## Acceptance status

**This revision is not yet a validated replacement for the curated workbook.**
The revised autosomal audit matches reference counts and ordered labels on chr1,
chr2, chr3, chr4, chr5, chr6, chr11, chr14, chr21 and chr22. It restores the additional Ray
event near chr4 180.265 Mb and removes the two flagged chr6 events near
91.54–91.67 Mb. The sparse returning pair near chr6 32 Mb is also removed; chr2
has one net Diane event at 135,662,845 bp in the reviewed region. Differences remain on
chr7–10, chr12–13, chr15–20. Count and label-order agreement alone does not
establish exact event correspondence. Passing synthetic software tests does not
establish accuracy on a family dataset.

The updated local audit is `local-output/rp-joint-quality-20261218-a02/REPORT.md`.
It is intentionally kept outside tracked files because its diagnostics concern
private family data. The reference workbook hashes were checked against the
stored extraction before this comparison; neither source workbook changed.

The user's updated curated workbook is the acceptance reference for segment
structure and RP assignments, allowing small bp shifts, with one outstanding
assignment/RP exception each near chr4 34 Mb, chr8 141–150 Mb, and chr19 53–54 Mb.
No chromosome names, personal kit labels or curated target positions are used
as production selection rules. Private source files and workbooks are not edited.

`tools/audit_rp_revision.py` compares an engine against a local reference
extraction without creating or overwriting a workbook. It records raw count and
ordered-label checks and per-event decisions; these are initial acceptance
checks, not proof that two coordinate lists describe the same events.
