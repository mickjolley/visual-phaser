# Visual phasing — prioritized correction report

**Source:** &lt;synthetic example workbook&gt;
**Operation:** report only · **Output:** report only / not written
**Report:** not written by library API
**Evidence:** {'raw_snps': None, 'dna_dir': None, 'vp_config': None, 'config_only': False, 'raw_genotypes': False, 'cousins': False, 'numeric_tables': True, 'graphics': False}
**Checker:** report schema 1; installed checkout (commit not recorded)

1 chromosomes; 0 obvious/structural entries; 1 missing items; 0 RP reviews; 0 remaining diagnostics.

Input retained. Populated assignments, factual anchors and RP boundaries are never automatically changed. Scores and margins are not probabilities. A contradiction under trusted inputs still requires verification of those inputs.

## 1. Correct these first

No supported actions in this category.

### Verify factual anchor

No factual-anchor conflict identified.

## 2. Fill missing information

| ID / location | Problem / missing item | Action / proposed value | Confidence / probability |
|---|---|---|---|
| A001 Chr19 I17 | Ray maternal: fill #FF00FF is not a recognized grandparent color; text='' | Billson — planned blank fill; not written | Unique under conservative model and sensitivity checks; probability not estimated |

1 permitted blank fills planned; 0 actually written. Missing RP labels remain review-only.

## 3. Suggested RP placement refinements

No supported actions in this category.

RP labels belong to the right edge of the labeled block. Candidate marker brackets are evidence windows, not exact crossover coordinates or confidence intervals. Inspect the named pairwise regions/raw calls; a short segment, cousin endpoint or absent accepted match alone does not prove a missing boundary. Factual anchors retained; one/two-event proposals remain review-only. Transition mode: fixed

## 4. Alternative hypotheses

### Correction hypotheses by interval

H0 retains existing assignments and completes unknowns. Ties are ambiguity; prior-driven gains do not establish corrections. Inferior and protected-anchor-changing paths remain available in the raw API and explicit legacy reports.

### Chr19 I — 2,000,000–6,000,000 bp

Model review status: Retain / ambiguous
Related actions: A001
Context: left H; fixed assignments, gap 1,999,999–2,000,000 bp; right no mapped adjacent core. Map review: False; omitted cuts: 0.

| Hypothesis | Cost | Gain vs H0 | Observed evidence | Caveats |
|---|---:|---:|---|---|
| H0 Retain / complete | 1.000 | +0.000 | raw not supplied; FIR 0 → 0; MATCH 0 → 0; absolute cousin 0 → 0; shared-side 0 → 0 | H0 comparator; 1 tied paths; sensitivity 1.000; probability not estimated |

Sensitivity family minima: (('H0 Retain / complete', 1.0), ('H1 Change one assignment', 9.0), ('H2 Change multiple assignments', 18.0)). Search covers only the tested candidate grid.

## 5. Remaining findings and technical details

### Chromosome coverage

| Sheet | Blocks | Boundaries | Ignored | Incomplete | Numeric / image / SNP checks |
|---|---:|---:|---:|---:|---|
| Chr19 | 2 | 1 | 0 | 1 | 0 / 0 / 0 |

**Ignored boundary scope:** none recorded

### Remaining diagnostics


### Input, thresholds, coverage and inference notes

~~~text
Selected thresholds: {'snp_cluster_bp': 100000, 'snp_min_cluster': 3, 'cousin_min_cm': 7.0, 'cousin_min_snps': 200, 'rp_group_bp': 400000, 'segment_join_bp': 100000, 'rp_pad_bp': 100000, 'rp_axis': 'auto'}
Transition map archive: shipped Build 37 archive
VISUAL PHASING CONSISTENCY CHECK
==============================================================================
Workbook: <synthetic example workbook>
Read-only; RP markers refer to the right edge of each block.
Phase assignments: checked
Graphics: disabled
Detected layout: name column G, first block H, RP row 9, sibling rows: Diane 11-12, Tom 14-15, Ray 17-18.
Inferred grandparent palette (maternal row precedes paternal):
  maternal #7030A0 Billson
  maternal #92D050 Whalen
  paternal #0070C0 Koran
  paternal #ED7D31 Schumacher
Correction hypotheses: local same-grid review, 0–2 internal track switches, fixed; no cousin or raw DNA requirement; no corrections written.

NUMERIC SIBLING-PAIR TABLES / RP MAPPING
------------------------------------------------------------------------------
Provisional maps: endpoint grouping 400000 bp; fragment join 100000 bp; RP padding 100000 bp.
Chr19: 1 numeric segments; 2 of 2 cores mapped (explicit map override).
  Chr19 H–I: 64 named states; 2 inference intervals (2 original cores); map-weighted boundaries=0; objective 1.000; sensitivity 1.000.
~~~
