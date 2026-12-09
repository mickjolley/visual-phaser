# Troubleshooting

- **Invalid class string / Excel unavailable:** use the default
  `WORKBOOK_BACKEND = 'offline'`. Creation, cousin append and realignment all work
  without Excel or COM. The optional `com` backend requires desktop Microsoft
  Excel and `requirements-excel.txt`; LibreOffice cannot supply Excel automation.
- **Locked workbook or save error:** close the workbook and retry. The original
  and any sibling exports are retained on failure. The fork does not terminate
  your Calc or Excel session. Check available disk space and directory write access.
- **Assembly not verified:** inspect vendor metadata and trusted build markers;
  never set INPUT_BUILD just to bypass an error. All supported physical bounds
  are GRCh37. Custom maps require independently verified MAP_BUILD.
- **Rare coordinate differences between vendor files:** disagreement at up to 1%
  of shared sampled markers produces a warning instead of stopping the run.
  Differing-coordinate markers are excluded from that pair's exact
  `(rsid, chromosome, position)` merge; no positions are shifted or converted.
  The warning appears in Program Output and the run's exported audit JSON.
  Sparse differences alone do not prove different builds. Disagreement above
  the limit still blocks the run; independent GRCh37 metadata and reference-marker
  validation remain active regardless of this tolerance.
- **Sparse anchor catalog:** two chr1 anchors are pinned from the primary
  [NCBI GEO platform submission](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GPL17913)
  (rs3094315 at 752566; rs3131972 at 752721, build 37.1). BUILD_MARKERS extends
  this small catalog using additional trusted references.
  Missing anchors are reported as zero verified markers, never inferred as
  successful independent build verification. Cross-kit agreement alone proves
  neither assembly nor strand. Palindromic sites cannot establish strand.
- **NO_DATA:** the chromosome is absent in at least one kit; other pairs continue.
  **INSUFFICIENT_OVERLAP:** no shared keys or too few informative observations.
  **NO_REPORTED_SEGMENT:** observations exist but no segment passes cutoffs.
  These are evidence statuses, not proof of no IBD relationship.
- **Duplicate rows:** identical normalized calls and agreeing same-position marker
  aliases collapse. A complete unambiguous call can be retained alongside a
  compatible missing duplicate and logged, without filling in the missing call.
  All-incomplete duplicates remain UNKNOWN. Genuine conflicting calls fail under
  the default DUPLICATE_POLICY.
  With the explicit `unknown` policy, every observation at the conflicted locus
  is rejected as UNKNOWN and logged; no genotype is selected. Within one input
  file, an rsID mapped to conflicting coordinates always fails. No many-to-many
  marker merge is allowed.
- **VCF rejected:** choose a sample explicitly if there is more than one; every
  row needs sample GT. REF/ALT are not a genotype. Missing, haploid and unsupported
  alleles become UNKNOWN rather than fabricated diploid calls.
- **Cannot fit a boundary:** increase TRACK_WIDTH_PT for a new project or review
  the explicit BP mapping and geometry in Excel. Very close candidates may remain
  infeasible. No genuine event is discarded by pixel tolerance. Offline width
  generation has no Excel accuracy guarantee.
- **Map-limited segment:** lengths outside either map endpoint are unknown and do
  not pass reporting cutoffs; candidate evidence is retained. Reduced maps support
  interpolation, not fine-scale hotspot inference.
- **Changed cousin import:** identical imports are idempotent. Set APPEND_POLICY
  to `replace` for changed owned cousin evidence; original reports remain per run.
  Changed sibling inputs require a new aligned reference project.
- **Legacy preset:** upstream no-call, cutoff, repair and endpoint behavior can
  differ intentionally from improved mode. Normalization and workbook safety
  remain active. This is not a certification of upstream scientific assumptions.

Tests use synthetic data. No Excel version, DPI setting, private input mode or
whole-genome capacity is certified unless listed as actually tested in status.
