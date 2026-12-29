# Experimental chromosome-wide inference

Display scaling is independent of inference: `LINEAR_CHROMOSOME` accepts
`True` (cM), `False` (BP), or `'lmo'` (legacy marker order with Mb ruler labels).

The [comprehensive improved-mode README](IMPROVED_MODE_README.md) documents the
current GUI pipeline, legacy differences, parameter rationale, literature and tests.

`vp_joint_inference.py` implements a chromosome-wide inheritance-vector search.
It is selected in the GUI/config workflow by `RP_SET_RULES = 'improved'`. The
method remains experimental, with unresolved curated-reference disagreements.
`legacy` retains the original selector. Both the application and diagnostic CLI
call `vp_rp_pipeline.py`, so the GUI uses the same midpoint and FIR-quality rules.

Each sibling has one inheritance bit from each anonymous parent. A decoded
interval therefore has a jointly consistent sharing state in every sibling
comparison. Forward optimization and backward tracing select a path across the
whole chromosome, rather than assigning each transition independently. A
backward score pass records equally optimal alternatives, including candidates
that could have no crossover. A selected path does not establish biological truth.

The objective combines disagreement with segment calls, per-kit genotype
incompatibility over possible biallelic founder genotypes, and crossover costs.
One kit's error is not counted as independent evidence in every pair containing
that kit. Partial no-calls are missing; multiallelic loci are omitted from this
biallelic model. Repeated probe positions are masked rather than overweighted.
Positive HIR/FIR calls carry more disagreement cost than black intervals, since
black can simply mean that the scanner did not accept a HIR segment.

The internally consistent flank pattern covering the most bases in each RP
cell is currently an anchor. Identical observations are combined so that
subdividing an interval cannot change that choice. UNKNOWN values constrain
neither genotype nor inheritance sharing.
Black intervals without an observed opposite-homozygous mismatch cluster
remain soft evidence but cannot impose a hard NIR constraint. This permits
joint inheritance to recognize a short HIR that the normal scanner did not
report. NIR support uses the existing `MM_DIST` clustering rule and does not
bridge large gaps between observed markers. A cluster is supporting evidence,
not proof that every mismatch is a true non-sharing call.
Recorded sparse-mismatch and marginal-FIR quality reviews are applied before
inference. The objective weights and anchoring policy remain provisional;
they are not calibrated error probabilities. Unique optimal assignments can
still be wrong when the evidence or objective is wrong.

Exact search covers two through six siblings. Larger families use a bounded
beam and explicitly report that the search is approximate. Neither parent is
identified as maternal or paternal without additional evidence. Two-sibling
and other tied child assignments remain marked ambiguous.

## Running the comparison

Generate an improved RP decisions JSON with the genomic interval audit first.
Then run, using your local paths:

```powershell
python tools/infer_rp_chromosomes.py `
  --config C:/path/to/VP_config_family.py `
  --decisions C:/path/to/workbook_rp_decisions.json `
  --reference local-output/reference/extraction.json `
  --output local-output/chromosome-inference-new-run
```

The default uses existing retained RP groups as the candidate grid. Every
source evidence interval still contributes to the objective. `--grid observed`
instead permits changes at every observed genomic interval boundary; it can
recover events lost by upstream grouping but can also introduce false events.
Neither grid currently satisfies the full reference acceptance target.

The output directory must be new. The command reads local DNA and writes only
the separate report directory. It does not edit a source workbook, config,
segment table, SNP graphic, or GUI setting. No curated labels, coordinates, or
event counts enter inference; reference comparisons run after decoding.

Outputs:

- `REPORT.md`: chromosome-level results and reference acceptance status.
- `inference.json`: original observations, inferred intervals, candidate
  decisions, eliminated candidates, tied alternatives, and applied reviews.
- `evidence-corrections.csv`: disagreements between the inferred path and
  the quality-adjusted observations. These are hypotheses, not edits to DNA.

## Displaying inferred HIR

Every covered lower-band state is drawn from one selected joint-inference path:
HIR blue, NIR black, FIR orange. This includes HIR below `HIR_CUTOFF` and
intervals with equally optimal alternative explanations. The graphic displays
the selected hypothesis; it does not establish certainty. Uncovered regions
remain grey and the observed SNP band is preserved.

Old scanner colors are replaced where they disagree with this path. Retaining
old blue underneath inferred blue can create impossible all-HIR combinations,
even though the inference itself is consistent. The publisher therefore checks
the serialized PNG bands jointly at every pixel on every modeled autosome and
refuses inconsistent output. Covered pixels cannot be hidden as grey to pass
this check. Checking only the inference JSON is insufficient.

`HIR_CUTOFF` continues to filter the scanner's reported segment tables. It does
not filter these inferred blue intervals. To create a new workbook from an
existing inference review workbook:

```powershell
python tools/render_inferred_hir.py `
  --workbook local-output/review/workbook.xlsx `
  --inference local-output/review/inference.json `
  --output local-output/review-with-inferred-HIR.xlsx
```

The tool refuses to overwrite an existing workbook. It preserves the source,
RP positions, column widths, assignments and scanner tables, and writes a
`.hir_display.json` sidecar documenting the displayed inferred intervals.

## FIR provenance and marker spacing

The experimental inference tool now annotates every observed FIR span before
decoding. It records the number of called/equal/nonidentical raw SNPs, the
longest unrepaired equal run, whether an unrepaired run independently passes
the existing FIR SNP and cM thresholds, maximum marker gap, and marker density
relative to equally sized flanking windows. Raw SNPs and scanner tables remain
unchanged.

A repair-dependent FIR island loses its hard-anchor status only when its
relative called-marker density is below 0.5, both complete joint flanks agree
and are inheritance-consistent, each flanking NIR has positive raw
opposite-homozygous support, and the island has no missing pair coverage. Its
disagreement cost then uses the HIR weight multiplied by capped relative
density. The global search can still retain the island when other evidence
supports it. Directly supported FIR and dense repaired islands retain their
normal evidence weight. The 0.5 density ratio is a provisional quality
heuristic, not an established genetic threshold or error probability.

Each chromosome's `fir_evidence_reviews` records both retained and softened
FIR evidence. This check runs in the GUI's improved workflow and the diagnostic
CLI. Legacy RP selection and the underlying repair/scanner remain unchanged.

## Uncertain NIR/HIR transitions

The experimental inference tool also reviews unsupported NIR intervals after
its initial decode. When distinct flanks have positive NIR SNP support and
admit exactly one sibling's single crossover, a fully covered intervening gap
without a NIR cluster can replace its two RP candidates with one midpoint.
Directional segment observations inside that gap become UNKNOWN for a second
decode; the original SNP genotype evidence remains active. The uncertainty
bounds, proposed sibling and decoded outcome are saved in
`uncertain_transition_reviews`. This is a placement heuristic, not an exact
recombination coordinate. It preserves FIR transitions, positive NIR clusters,
internal candidate RPs and missing coverage. Unchanged FIR relationships among
additional siblings do not prevent the rule from checking all comparisons.
It runs in both the GUI's improved workflow and the diagnostic CLI.

## Acceptance target

The curated workbook is the reference for segment structure and RP assignments.
Allow small coordinate differences, since its RP positions are reconstructed
from worksheet geometry. The target is no unexplained event differences outside
the documented regions and at most two within each of:

- Chromosome 4, near 34 Mb.
- Chromosome 8, near 141–150 Mb.
- Chromosome 19, near 53–54 Mb.

Those exceptions do not exempt the rest of their chromosomes. Ordered event
alignment distinguishes missing, extra, and differently assigned events. Its
5 Mb maximum association distance prevents remote events being paired; that
comparison limit is not a biological grouping tolerance. Coordinate offsets
are retained separately and still require validation. Region coordinates are
provisional: an event outside the documented ranges is not automatically waived.

The initial conservative pass supplies a coherent hypothesis for all 225
conflicting observed intervals, while matching curated counts and ordered labels
on 13 of 22 autosomes. Correcting unsupported NIR anchors increases that
agreement to 14 of 22, including chromosome 4. It preserves the four late
chromosome-1 events and the short chromosome-4 Ray event.
It still fails the acceptance target on other
events. Zero model conflicts is a property of the representation, not evidence
that those remaining failures have been fixed. Improved mode is now available
in the application but retains its experimental status and diagnostics.

Normal runs write final paths to `chromosome_inferences` and pixel checks to
`rendered_inheritance_audits` in `<workbook>_rp_decisions.json`. The older
`chromosomes` entries preserve the local candidate decisions for inspection;
they are no longer the final RP selection in improved mode. `AUTO_REC_PNTS`
and `AUTO_RP_ASSIGN` retain their normal roles. X uses the legacy selector;
cousin appends keep the saved reference layout and existing cousin analysis.

## Optional map-weighted transition prior

The existing chromosome-wide decoder now supports an opt-in local,
sex-specific Bhérer transition objective, as well as a sex-average
control and the original fixed-cost mode. See
[BHERER_INFERENCE_README.md](BHERER_INFERENCE_README.md) for configuration,
map sources, calibration assumptions, uncertainty windows, audits and tests.
