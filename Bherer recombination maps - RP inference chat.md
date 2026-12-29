The published literature suggests that our **1 cM / 75 SNP thresholds are aggressive for conventional pairwise IBD detection, but reasonable for generating provisional recombination point (RP) candidates among known full siblings.**

Several studies are particularly relevant to what we are developing.

## **1. Published thresholds**

| Method                              | Year | Minimum genetic length      | Minimum SNP count                           |
| ----------------------------------- | ---- | --------------------------- | ------------------------------------------- |
| IBIS — general IBD                  | 2020 | 7 cM                        | 448                                         |
| IBIS — IBD2 (FIR)                   | 2020 | 2 cM                        | 192                                         |
| hap-IBD — phased data               | 2020 | 2 cM                        | Configurable                                |
| snipar — known siblings             | 2022 | 0.01 cM smoothing threshold | Probabilistic                               |
| HAPI2 — nuclear family phasing      | 2024 | Not a fixed cM threshold    | 10 informative SNPs for crossover detection |
| **Our Visual Phaser configuration** | 2026 | **1 cM**                    | **75**                                      |

These methods have different objectives, so their thresholds are not directly interchangeable.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

PMC+3



## **2. IBIS: evidence for different HIR and FIR thresholds**

Seidman et al. (2020), [Rapid, Phase-free Detection of Long Identity-by-Descent Segments Enables Effective Relationship Classification](https://pmc.ncbi.nlm.nih.gov/articles/PMC7118564/?utm_source=chatgpt.com), is particularly relevant because IBIS operates on unphased genotypes.

The authors found that IBD2 segments could be detected reliably at substantially shorter lengths than general IBD segments.

Using their default FIR thresholds of 2 cM and 192 markers:

| True segment length | Sensitivity | Positive predictive value |
| ------------------- | ----------- | ------------------------- |
| 1–3 cM              | 33%         | 97%                       |
| 3–5 cM              | 86%         | 99%                       |

The authors also suggested that users could lower these thresholds to improve sensitivity, given the consistently high positive predictive values in their IBD2 experiments.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

PMC



The implication for Visual Phaser is that lowering the FIR threshold may be statistically more defensible than lowering the HIR threshold. However, neither should be treated as conclusive evidence in isolation.

## **3. HAPI2: probably the most relevant study for our project**

The 2024 paper [Reconstructing parent genomes using siblings and other relatives](https://pmc.ncbi.nlm.nih.gov/articles/PMC11118276/?utm_source=chatgpt.com) is particularly close to our objective.

HAPI2 performs phasing using siblings, including families for which neither parent has been genotyped.

For their experimental analysis, the authors used:

```plaintext
--err_min 1
--err_dist 5
--detect_co 10
```

These parameters respectively control the recombination criterion for flagging suspected errors, the maximum number of consecutive informative markers considered in an error group, and the number of downstream informative sites required to retain a crossover assignment.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

pmc.ncbi.nlm.nih.gov



**They used 10 informative SNPs to support a crossover**, rather than requiring hundreds of SNPs or a minimum segment length in cM.

This is strong methodological support for our proposed second, raw-SNP-based RP discovery mechanism.

Importantly, their definition of an informative SNP is not necessarily identical to our count of incompatible SNP triplets.

## **4. snipar: sibling-specific IBD inference**

Young et al. (2022), [Mendelian imputation of parental genotypes improves estimates of direct genetic effects](https://pmc.ncbi.nlm.nih.gov/articles/PMC9197765/?utm_source=chatgpt.com), developed a hidden Markov model specifically for inferring IBD between known siblings.

It incorporates:

- Population allele frequencies.
- Linkage disequilibrium (LD).
- Genotyping-error probabilities.
- Genetic distance between consecutive SNPs.
- Smoothing of improbable short inheritance-state excursions.

They optimized their parameters using 31 families with both parents genotyped.

Validated sibling IBD-state inference

# **99.65%**

Optimal smoothing threshold

**0.01 cM**

Genotyping error probability

**0.0001**

The 0.01 cM parameter is a smoothing threshold rather than a minimum detectable IBD segment length. Nevertheless, the study demonstrates why a family-specific statistical model can operate at much finer resolution than conventional pairwise segment detection.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

pmc.ncbi.nlm.nih.gov+1



## **5. Why 75 SNPs is not necessarily 75 pieces of evidence**

Consider detecting HIR between two people.

At a biallelic SNP with population allele frequencies \\(p\\) and \\(q=1-p\\), the probability of opposite homozygotes under IBD0, assuming Hardy–Weinberg equilibrium and independent ancestral alleles, is:

\\[ P(\mathrm{IBS0}\mid\mathrm{IBD0})=2p^2q^2 \\]

If we provisionally assume independence between 75 SNPs, the probability of encountering no opposite homozygotes is:

\\[ P(\mathrm{no\ IBS0})=(1-2p^2q^2)^{75} \\]

### **Probability of a coincidental HIR-compatible run**

Number of independent SNPs

75

10

75

200

250

Minor allele frequency

25%

Probability of no opposite homozygotes under IBD0

# **0.4220%**

Illustrative independence model, not an empirical false-positive rate.

The principal problem is that adjacent SNPs are not independent because of LD. SNP informativeness also varies considerably with allele frequency.

This explains why snipar explicitly weights observations according to LD, and why hap-IBD uses minimum marker counts to guard against misleading results in low-density regions.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

pmc.ncbi.nlm.nih.gov+1



## **6. What our own experiments suggest**

Reducing the HIR SNP threshold from 200 to 75, while retaining the 1 cM threshold, produced:

### **Effect of lowering HIR_SNP_MIN**

Detected MATCH segments

200 SNPs

484

75 SNPs

766

Final inferred RP locations

200 SNPs

359

75 SNPs

365

- MATCH segments increased by **58.3%**.
- Final inferred RP locations increased by only **1.7%**.

This is encouraging: our downstream joint inference rejected or absorbed much of the additional segment evidence rather than turning it into additional RPs.

It does not, however, establish that every newly inferred RP is genuine.

## **7. My recommended configuration**

I would retain:

```python
HIR_CUTOFF = 1.0
FIR_CUTOFF = 1.0

HIR_SNP_MIN = 75
FIR_SNP_MIN = 75
```

But formally distinguish three stages:

| Stage                     | Primary purpose                                        |
| ------------------------- | ------------------------------------------------------ |
| Segment detection         | High sensitivity; generate provisional candidates      |
| Raw SNP discovery         | Find missed RPs, including sub-1-cM transitions        |
| Chromosome-wide inference | Resolve competing hypotheses and suppress spurious RPs |

For the raw-SNP discovery module, I would additionally test the following evidence categories, inspired by HAPI2:

| Supporting informative loci | Proposed treatment                      |
| --------------------------- | --------------------------------------- |
| 1                           | Possible genotyping error               |
| 2–4                         | Weak candidate                          |
| 5–9                         | Candidate requiring additional scrutiny |
| 10 or more                  | Stronger candidate                      |

These are proposed engineering categories, not validated confidence levels.

Our Chr19 example, with eight conflicting SNPs supporting the intermediate inheritance state, illustrates why it would be undesirable to impose 10 informative SNPs as an absolute rejection threshold.

## **8. Longer-term direction**

The literature leads me toward replacing our fixed crossover penalty eventually with a **genetic-distance-dependent transition probability**, as used by sibling-specific HMM methods.

An improved objective would take into account:

- The probability of a crossover within the genetic interval.
- Genotyping-error probability.
- SNP informativeness and LD.
- Crossover interference within the same meiosis.
- Whether nearby crossovers occurred in the same sibling or in different siblings.

That last distinction is particularly relevant to Chr19: crossover interference within one meiosis should not be used to penalize two nearby crossovers occurring in separate siblings.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

pmc.ncbi.nlm.nih.gov



**Overall, the literature supports moving toward more sensitive initial detection followed by more sophisticated inheritance-state inference, rather than attempting to find a universally reliable cM or SNP-count cutoff.**

**Yes. Ideally, we would use a high-resolution, sex-specific local recombination map.** This would be a substantial improvement over our current fixed crossover penalty.

A crossover occurring within a known recombination hotspot should incur a lower penalty than one occurring within a recombination coldspot, given otherwise equivalent SNP evidence.

## **1. Physical distance versus genetic distance**

Two intervals of identical physical length can have very different probabilities of recombination.

Illustrative recombination rates across three 100 kb regionsHypothetical example, not measured Chr19 recombination rates.

| Region   | Physical length | Genetic length | Approx. transmission-switch probability |
| -------- | --------------- | -------------- | --------------------------------------- |
| Coldspot | 100 kb          | 0.01 cM        | 0.01%                                   |
| Typical  | 100 kb          | 0.10 cM        | 0.10%                                   |
| Hotspot  | 100 kb          | 1.00 cM        | 0.99%                                   |

A high-resolution genetic map already incorporates this local variation through the changing slope of cumulative genetic distance versus physical position.

## **2. Published recombination maps**

An excellent candidate for our project is:

**Bhérer, Campbell and Auton (2017)** — [Refined genetic maps reveal sexual dimorphism in human meiotic recombination at multiple scales](https://pmc.ncbi.nlm.nih.gov/articles/PMC5414043/?utm_source=chatgpt.com).

Their research incorporates 104,246 informative meioses and provides fine-scale recombination maps for both sexes.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

pmc.ncbi.nlm.nih.gov



The [downloadable maps on GitHub](https://github.com/cbherer/Bherer_etal_SexualDimorphismRecombination?utm_source=chatgpt.com) include:

- Female-specific rates.
- Male-specific rates.
- Sex-averaged rates.
- European population-specific maps.
- **GRCh37 (Build 37) coordinates**, compatible with appropriately aligned genealogy SNP data.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub



This seems particularly well suited to our Visual Phaser application.

## **3. Deriving the crossover penalty**

The genetic distance between adjacent SNPs is:

\\[ d=\frac{G(x_2)-G(x_1)}{100} \\]

where \\(G(x)\\) is cumulative genetic distance in cM and \\(d\\) is measured in Morgans.

Using the Haldane mapping function, the probability of switching inherited homologs is:

\\[ r(d)=\frac{1-e^{-2d}}{2} \\]

For small genetic intervals, \\(r(d)\approx d\\). This is a useful initial model without crossover interference.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://faculty.washington.edu\&sz=32)

faculty.washington.edu



The relative penalty for a crossover rather than no crossover becomes:

\\[ C\_{\mathrm{RP}}=-\ln\left(\frac{r}{1-r}\right) \\]

### **Genetic-distance-dependent RP penalty**

Genetic interval length

**1.93 cM**

Switch probability

# **1.8932%**

Relative log penalty

# **3.948**

Natural-log likelihood units, not directly comparable with our current heuristic penalty.

A simple Python implementation would be:

```python
from math import expm1, log, log1p


def crossover_penalty(delta_cm):
    d = delta_cm / 100.0
    r = -0.5 * expm1(-2.0 * d)

    # Numerical safeguard only.
    r = max(r, 1e-12)

    return log1p(-r) - log(r)
```

The genotyping-error penalty would also need recalibration into compatible likelihood units.

## **4. Application to our Chr19 problem**

For the proposed crossover assignments:

| Event | Possible breakpoint interval |
| ----- | ---------------------------- |
| Ray   | 51.320580–51.379893 Mb       |
| Tom   | 51.450534–51.614461 Mb       |

We could extract the local recombination rates across both intervals and compare:

- The probability of one Diane crossover.
- The probability of one Ray crossover and one Tom crossover.
- The probability that the conflicting SNPs instead arise from genotyping errors.

If both intervals contain recombination hotspots, the double-crossover hypothesis may become more plausible.

Importantly, Ray's and Tom's crossovers occurred in **separate meioses**. Crossover interference within a single meiosis should not penalize their physical proximity to one another.

We should also score the entire feasible breakpoint interval rather than arbitrarily selecting one SNP coordinate.

## **5. Proposed extension to our inference engine**

```python
USE_LOCAL_RECOMBINATION_MAP = True
USE_SEX_SPECIFIC_MAPS = True

RECOMBINATION_MAP_BUILD = 37
RECOMBINATION_MAP_SOURCE = "Bherer_2017"
```

The objective would evolve from:

\\[ J=C\_{\mathrm{RP}}N\_{\mathrm{RP}} +C\_{\mathrm{error}}N\_{\mathrm{errors}} \\]

to:

\\[ J=-\ln P(\text{inheritance transitions}) -\ln P(\text{observed genotypes}\mid\text{inheritance}) \\]

This is conceptually similar to the HMM approach employed by snipar, which uses genetic distance to determine sibling IBD-state transition probabilities.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

pmc.ncbi.nlm.nih.gov



I would use the recombination map as a **soft probabilistic prior**, never as an absolute veto against a crossover. Population-average recombination maps cannot perfectly predict an individual parent's recombination events.

A particularly worthwhile next experiment would be to plot the Bhérer male and female recombination rates across **Chr19, 49–53 Mb**, superimpose our proposed RPs, and see whether the local map independently supports the double-crossover hypothesis.


**Yes. Ideally, we would use a high-resolution, sex-specific local recombination map.** This would be a substantial improvement over our current fixed crossover penalty.

A crossover occurring within a known recombination hotspot should incur a lower penalty than one occurring within a recombination coldspot, given otherwise equivalent SNP evidence.

## **1. Physical distance versus genetic distance**

Two intervals of identical physical length can have very different probabilities of recombination.

Illustrative recombination rates across three 100 kb regionsHypothetical example, not measured Chr19 recombination rates.

| Region   | Physical length | Genetic length | Approx. transmission-switch probability |
| -------- | --------------- | -------------- | --------------------------------------- |
| Coldspot | 100 kb          | 0.01 cM        | 0.01%                                   |
| Typical  | 100 kb          | 0.10 cM        | 0.10%                                   |
| Hotspot  | 100 kb          | 1.00 cM        | 0.99%                                   |

A high-resolution genetic map already incorporates this local variation through the changing slope of cumulative genetic distance versus physical position.

## **2. Published recombination maps**

An excellent candidate for our project is:

**Bhérer, Campbell and Auton (2017)** — [Refined genetic maps reveal sexual dimorphism in human meiotic recombination at multiple scales](https://pmc.ncbi.nlm.nih.gov/articles/PMC5414043/?utm_source=chatgpt.com).

Their research incorporates 104,246 informative meioses and provides fine-scale recombination maps for both sexes.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

pmc.ncbi.nlm.nih.gov



The [downloadable maps on GitHub](https://github.com/cbherer/Bherer_etal_SexualDimorphismRecombination?utm_source=chatgpt.com) include:

- Female-specific rates.
- Male-specific rates.
- Sex-averaged rates.
- European population-specific maps.
- **GRCh37 (Build 37) coordinates**, compatible with appropriately aligned genealogy SNP data.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub



This seems particularly well suited to our Visual Phaser application.

## **3. Deriving the crossover penalty**

The genetic distance between adjacent SNPs is:

\\[ d=\frac{G(x_2)-G(x_1)}{100} \\]

where \\(G(x)\\) is cumulative genetic distance in cM and \\(d\\) is measured in Morgans.

Using the Haldane mapping function, the probability of switching inherited homologs is:

\\[ r(d)=\frac{1-e^{-2d}}{2} \\]

For small genetic intervals, \\(r(d)\approx d\\). This is a useful initial model without crossover interference.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://faculty.washington.edu\&sz=32)

faculty.washington.edu



The relative penalty for a crossover rather than no crossover becomes:

\\[ C\_{\mathrm{RP}}=-\ln\left(\frac{r}{1-r}\right) \\]

### **Genetic-distance-dependent RP penalty**

Genetic interval length

**1.93 cM**

Switch probability

# **1.8932%**

Relative log penalty

# **3.948**

Natural-log likelihood units, not directly comparable with our current heuristic penalty.

A simple Python implementation would be:

```python
from math import expm1, log, log1p


def crossover_penalty(delta_cm):
    d = delta_cm / 100.0
    r = -0.5 * expm1(-2.0 * d)

    # Numerical safeguard only.
    r = max(r, 1e-12)

    return log1p(-r) - log(r)
```

The genotyping-error penalty would also need recalibration into compatible likelihood units.

## **4. Application to our Chr19 problem**

For the proposed crossover assignments:

| Event | Possible breakpoint interval |
| ----- | ---------------------------- |
| Ray   | 51.320580–51.379893 Mb       |
| Tom   | 51.450534–51.614461 Mb       |

We could extract the local recombination rates across both intervals and compare:

- The probability of one Diane crossover.
- The probability of one Ray crossover and one Tom crossover.
- The probability that the conflicting SNPs instead arise from genotyping errors.

If both intervals contain recombination hotspots, the double-crossover hypothesis may become more plausible.

Importantly, Ray's and Tom's crossovers occurred in **separate meioses**. Crossover interference within a single meiosis should not penalize their physical proximity to one another.

We should also score the entire feasible breakpoint interval rather than arbitrarily selecting one SNP coordinate.

## **5. Proposed extension to our inference engine**

```python
USE_LOCAL_RECOMBINATION_MAP = True
USE_SEX_SPECIFIC_MAPS = True

RECOMBINATION_MAP_BUILD = 37
RECOMBINATION_MAP_SOURCE = "Bherer_2017"
```

The objective would evolve from:

\\[ J=C\_{\mathrm{RP}}N\_{\mathrm{RP}} +C\_{\mathrm{error}}N\_{\mathrm{errors}} \\]

to:

\\[ J=-\ln P(\text{inheritance transitions}) -\ln P(\text{observed genotypes}\mid\text{inheritance}) \\]

This is conceptually similar to the HMM approach employed by snipar, which uses genetic distance to determine sibling IBD-state transition probabilities.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

pmc.ncbi.nlm.nih.gov



I would use the recombination map as a **soft probabilistic prior**, never as an absolute veto against a crossover. Population-average recombination maps cannot perfectly predict an individual parent's recombination events.

A particularly worthwhile next experiment would be to plot the Bhérer male and female recombination rates across **Chr19, 49–53 Mb**, superimpose our proposed RPs, and see whether the local map independently supports the double-crossover hypothesis.

>  the Bhérer male and female recombination rates across **Chr19, 49–53 Mb**, superimpose our proposed RPs, and see whether the local map independently supports the double-crossover hypothesis


The results are quite interesting. **The Bhérer recombination map independently favors the maternal interpretation of the proposed Ray–Tom double crossover, and both proposed breakpoint ranges contain substantial recombination activity.**

I used the European-specific, sex-specific Build 37 maps from [Bhérer et al. (2017)](https://github.com/cbherer/Bherer_etal_SexualDimorphismRecombination?utm_source=chatgpt.com). These maps were developed from data covering 97,723 meioses of individuals of European origin.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub



## **1. Chr19 recombination map**

Chr19 male and female recombination rates and proposed breakpoint ranges

chr19_bherer_recombination.png — full-resolution plot.

The upper graph uses 10 kb mean rates; the lower graph uses 1 kb mean rates.

- **Green shading:** possible Ray RP locations.
- **Purple shading:** possible Tom RP locations.
- **Black horizontal dashed line:** best-fitting alternative single Diane RP range.
- **Black ticks:** the eight SNPs supporting the intermediate inheritance state.

## **2. Measured recombination rates**

I integrated the published genetic map across each proposed breakpoint range.

| RP interval                       | Length   | Female cM  | Male cM    |
| --------------------------------- | -------- | ---------- | ---------- |
| Entire 49–53 Mb region            | 4,000 kb | 13.172     | 10.292     |
| Ray: 51.320580–51.379893 Mb       | 59.3 kb  | **0.7812** | 0.0808     |
| Tom: 51.450534–51.614461 Mb       | 163.9 kb | 1.3945     | **1.6813** |
| Tom's narrower proposed bracket   | 3.34 kb  | 0.2192     | 0.2435     |
| Alternative single Diane RP range | 166.5 kb | 1.5089     | 1.8897     |

### **Mean local recombination rate**

Female

Male

cM/Mb

49–53 Mb baseline

3.29

2.57

Ray RP range

13.17

1.36

Tom RP range

8.51

10.26

Diane alternative range

9.06

11.35

### **The Ray RP is particularly interesting**

Female-to-male recombination rate ratio

# **9.67×**

Ray's breakpoint interval

Peak female recombination rate

# **116**

cM/Mb

The female hotspot at **51,377,163–51,379,893 bp** accounts for approximately **40.5%** of the total female recombination intensity within Ray's entire permissible breakpoint range.

This suggests that our original algorithm's representative Ray RP at 51,323,676 bp is less probable than some later positions within the same equally SNP-compatible range.

## **3. Probability of the double crossover**

Using Haldane's mapping function to approximate transmission-switch probabilities:

| Event                                 | Maternal probability | Paternal probability |
| ------------------------------------- | -------------------- | -------------------- |
| Ray crossover                         | 0.7752%              | 0.0808%              |
| Tom crossover                         | 1.3752%              | 1.6534%              |
| Both crossovers, in separate siblings | **0.01066%**         | **0.00134%**         |

Assuming independently occurring recombinations in the two separate meioses:

\\[ \frac{P(\text{maternal double})} {P(\text{paternal double})} \approx 7.98 \\]

**The local recombination map favors the maternal double-crossover hypothesis by approximately 8:1 over the paternal equivalent.**

This agrees with our previously proposed maternal grandparent assignments.

## **4. Does the map favor two crossovers over one?**

Not on its own.

I also enumerated the optimal raw-SNP breakpoint combinations, obtaining:

- 79 equally optimal single-crossover placements, requiring eight incompatible genotype calls.
- 2,618 equally optimal double-crossover placements, requiring zero incompatible genotype calls.

Using an illustrative Poisson recombination model over those permissible breakpoint intervals:

| Relative prior weight       | Maternal model | Paternal model |
| --------------------------- | -------------- | -------------- |
| Single crossover            | 1.000          | 1.000          |
| Double crossover            | 0.00722        | 0.000719       |
| Single-to-double prior odds | 139:1          | 1,391:1        |

However, compared with assuming a uniform recombination rate across the 49–53 Mb region, the actual hotspot distribution changes the relative double-crossover prior considerably:

- **Maternal double-crossover hypothesis:** 3.75 times more probable.
- **Paternal double-crossover hypothesis:** 0.48 times as probable.

Thus the local map substantially improves the case for the maternal double crossover, although the eight diagnostic SNPs are still the principal evidence for preferring two events over one.

These are model-based prior comparisons, not posterior confidence estimates.

## **5. Implications for Visual Phaser**

This experiment identifies three potential uses for a recombination map:

| Application                   | Benefit                                                          |
| ----------------------------- | ---------------------------------------------------------------- |
| RP discovery                  | More accurately evaluate competing crossover hypotheses          |
| RP localization               | Favor hotspots within otherwise equally compatible SNP intervals |
| Maternal/paternal orientation | Exploit differences between male and female recombination rates  |

The second application is particularly valuable. Instead of arbitrarily choosing the first equally valid SNP gap, we could select or rank the gaps according to their integrated local recombination probability.

**My conclusion:** incorporating the Bhérer maps into our chromosome-wide inference algorithm is well justified. The Chr19 example provides a particularly good regression test, combining raw-SNP evidence, independent recombination-map evidence, and cousin-based genealogical evidence.

The map should remain a probabilistic prior rather than a hard constraint, since individual recombination events need not follow population-average hotspot frequencies.

**The Bhérer maps are independent of the SNP arrays used by Ancestry and MyHeritage.** They are indexed by chromosome and physical position, not rsID. Linear interpolation provides genetic positions for SNPs falling between published map coordinates.

## **1. Map resolution and coverage**

Bhérer et al. divided the 22 autosomes into **833,754 SNP intervals** for estimating recombination rates.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

pmc.ncbi.nlm.nih.gov



The European-specific Chr19 files we downloaded contain 14,387 map positions per sex, covering approximately 0.261–59.058 Mb.

The file format is:

```plaintext
chr     pos       rate       cM
chr19   261033    0.0750935  0
chr19   280299    0.1370600  0.001446751371
chr19   288246    0.2077300  0.002535967191
```

| Field  | Meaning                                                |
| ------ | ------------------------------------------------------ |
| `chr`  | Chromosome                                             |
| `pos`  | Build 37 base-pair position                            |
| `rate` | Recombination rate in cM/Mb for the following interval |
| `cM`   | Cumulative genetic map position                        |

There is no requirement for an Ancestry or MyHeritage rsID to correspond exactly to a map position.

## **2. Interpolation**

The authors themselves provide an interpolation script: [interpolate_maps.R](https://github.com/cbherer/Bherer_etal_SexualDimorphismRecombination/blob/master/interpolate_maps.R?utm_source=chatgpt.com).

It linearly interpolates cumulative cM values at the requested interval endpoints and calculates recombination rates from their difference.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub



Published map positions

Tested SNP

Mathematically, for a SNP at position \\(x\\) between two map coordinates:

\\[ G(x)=G_1+ \frac{x-x_1}{x_2-x_1}(G_2-G_1) \\]

This assumes a constant estimated recombination rate within each published map interval.

## **3. Python implementation**

NumPy makes this particularly straightforward:

```python
import numpy as np
import pandas as pd

genetic_map = pd.read_csv(
    "female_chr19.txt",
    sep="\t",
)

snps_df["Female_cM"] = np.interp(
    snps_df["position"],
    genetic_map["pos"],
    genetic_map["cM"],
    left=np.nan,
    right=np.nan,
)
```

Repeat with the male and sex-averaged maps.

Our normalized SNP DataFrame could then contain:

```plaintext
rsid
chromosome
position
allele1
allele2
Female_cM
Male_cM
Average_cM
```

This works for Ancestry, MyHeritage, FTDNA and other genotyping platforms, irrespective of their individual SNP selections, provided their physical coordinates use the same genome build.

## **4. Important limitations**

| Situation                         | Recommended treatment                   |
| --------------------------------- | --------------------------------------- |
| SNP coincides with map coordinate | Direct lookup                           |
| SNP lies between map coordinates  | Linear interpolation                    |
| SNP lies outside map coverage     | Flag as unavailable                     |
| Large gap between map coordinates | Interpolate but flag reduced resolution |
| Genome build differs              | Convert coordinates before mapping      |
| Genotype itself is missing        | Do not interpolate the genotype         |

Bhérer et al. treated intervals greater than 50 kb as low-resolution regions in their fine-scale wavelet analysis. That would be a reasonable initial quality-warning criterion for our program as well.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pmc.ncbi.nlm.nih.gov\&sz=32)

pmc.ncbi.nlm.nih.gov



I have not calculated the exact coordinate overlap across specific Ancestry and MyHeritage chip versions, but exact overlap is unnecessary for this application.

## **5. Implications for Visual Phaser**

I would consider using the Bhérer maps as an alternative to our existing minimal genetic map (`min_map.txt`), supplying three cumulative genetic distances at every usable SNP.

- **Sex-averaged map:** conventional MATCH/HIR and FIR segment length calculations.
- **Female map:** maternal RP transition probabilities.
- **Male map:** paternal RP transition probabilities.
- **Raw physical positions:** genotype consistency and breakpoint discovery.

Interpolation could be performed once at import and cached with the normalized genotype data. Subsequent chromosome-wide inference would then have inexpensive access to all three maps.

**There is consequently no need to construct or maintain separate genetic maps for each commercial DNA testing platform.**

Yes. There is published support for both linear interpolation and spline-based methods. However, there is an important distinction between constructing a genetic map from observed crossovers and interpolating an existing, statistically refined genetic map.

For the Bhérer maps, I would favor linear interpolation.
1. Bhérer's statistical model already estimates local rates
Bhérer et al. divided the genome into SNP intervals and estimated the recombination rate within each interval using a Bayesian MCMC procedure. Each interval has its own estimated rate and associated uncertainty. 

pmc.ncbi.nlm.nih.gov

Their supplied interpolate_maps.R uses R's approx() function, which defaults to linear interpolation. 

GitHub

Consequently, linear interpolation is consistent with the underlying published model, rather than simply being a computational shortcut.
2. Linear versus spline versus polynomial interpolation
Illustrative comparison across a recombination hotspot
Linear
Monotonic cubic
Unconstrained spline / polynomial

Schematic example illustrating potential overshoot, not a numerical fit to the Bhérer data.
Property	Linear	Cubic spline	PCHIP monotonic cubic	High-order polynomial
Preserves published map nodes	Yes	Yes	Yes	Depends
Guarantees nondecreasing cM for monotonic input	Yes	No	Yes	No
Smooth local rate	No	Yes	Yes	Yes
Can produce negative recombination rates	No	Yes	No	Yes
Preserves Bhérer's interval-rate model	Yes	No	No	No
PCHIP (Piecewise Cubic Hermite Interpolating Polynomial) would be the most reasonable alternative to linear interpolation because it preserves monotonicity.
3. Relevant published literature
Study or software	Method and relevance
Bhérer et al., 2017 — refined human recombination maps	Interval-specific rate estimation and linear interpolation of the resulting maps.  pmc.ncbi.nlm.nih.gov
Berloff, Perola and Lange, 2002 — Spline methods for the comparison of physical and genetic maps	Uses cubic splines, Poisson processes and penalized likelihood to estimate recombination intensity from observed events.  pubmed.ncbi.nlm.nih.gov
A 3.9-cM-resolution human SNP linkage map, 2003	Found that interpolation could produce accurate genetic distances when the underlying linkage map was sufficiently dense.  PMC
R/qtl — interpPositions()	Uses linear interpolation, assuming a constant rate within each interval.  search.r-project.org
CrypticIBDcheck — SNPgenmap()	Uses linear interpolation and specifically warns that unrestricted splines can violate genetic map monotonicity.  rdrr.io
I did not find a direct empirical comparison establishing that cubic interpolation improves upon linear interpolation specifically for the Bhérer maps.
4. Implications for our Chr19 hotspot
Recall the female hotspot:
51,377,163–51,379,893 bp
Peak rate: 115.993 cM/Mb


The estimated genetic length of that 2,730 bp interval is approximately:
\[
\Delta G=115.993\times0.002730
=0.31666\text{ cM}
\]

Linear interpolation preserves the published constant rate throughout that interval.

A monotonic cubic spline would preserve its total genetic length but redistribute the estimated recombination probability within the interval.

An unrestricted spline might additionally introduce artificial oscillations near the hotspot boundaries.

Unless we have additional empirical information about the distribution of crossovers within those 2,730 bp, there is no demonstrated reason to prefer that redistribution.
5. A worthwhile empirical experiment
We could test the interpolation methods using the Bhérer maps themselves:
1. Remove selected map positions.
2. Reconstruct their cumulative cM coordinates using:
   - Linear interpolation.
   - PCHIP.
   - Conventional cubic splines.
3. Compare reconstructed values against the withheld original values.
4. Stratify errors by:
   - Marker spacing.
   - Local recombination rate.
   - Hotspots versus coldspots.
   - Male versus female maps.
5. Measure how each method affects our inferred RP probabilities.
This would measure reconstruction accuracy relative to the published map, although not necessarily accuracy relative to biological ground truth.

The Python alternative is simple:
from scipy.interpolate import PchipInterpolator

interpolator = PchipInterpolator(
    map_df["pos"],
    map_df["cM"],
    extrapolate=False,
)

snps_df["Interpolated_cM"] = interpolator(
    snps_df["position"]
)


My recommendation: keep np.interp() as the production default, with PCHIP as an experimental alternative for comparison. For our application, accurately preserving the published local recombination intensity is more important than producing a mathematically smooth curve.

I've implemented the Bhérer sex-specific recombination maps as a reusable module for our chromosome-wide inference algorithm.

**bherer_chromosome_inference.zip**

The package contains:

| File                            | Purpose                                                                            |
| ------------------------------- | ---------------------------------------------------------------------------------- |
| `bherer_inference.py`           | Genetic map interpolation, transition probabilities and chromosome-wide inference  |
| `test_bherer_inference.py`      | Seven automated tests                                                              |
| `README_Bherer_Inference.md`    | Mathematical methodology, configuration and Visual Phaser integration instructions |
| `chr19_regression_anchors.json` | Known flanking constraints for our Chr19 regression test                           |

## **1. Revised inference algorithm**

The principal change is replacing the fixed crossover penalty with a **local, sex-specific recombination probability**.

**Raw sibling SNPs + HIR/FIR segment tables**

Existing RP candidates + raw SNP candidate boundaries

**Bhérer male map**

Paternal transitions

**Bhérer female map**

Maternal transitions

**64-state chromosome-wide Viterbi inference**

Recombination probabilities, SNP compatibility and trusted cousin constraints

Ranked phase solution, revised RPs and inconsistency review

The module uses the refined European Build 37 maps, derived from 97,723 meioses. All 22 autosomes have been successfully tested for map loading.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub



## **2. Transition probability**

For successive SNP positions \\(x_1,x_2\\), we calculate the genetic distance separately for each parental sex:

\\[ d_s=G_s(x_2)-G_s(x_1) \\]

Using the Haldane mapping function, with \\(d_s\\) expressed in cM:

\\[ r_s=\frac{1-e^{-2d_s/100}}{2} \\]

For three siblings, there are six independent parental transmissions to consider. If a proposed transition involves \\(k_f\\) maternal switches and \\(k_m\\) paternal switches:

\\[ P\_{\mathrm{transition}}= r_f^{k_f}(1-r_f)^{3-k_f} r_m^{k_m}(1-r_m)^{3-k_m} \\]

The corresponding inference cost is:

\\[ C\_{\mathrm{transition}}=-\ln(P\_{\mathrm{transition}}) \\]

This naturally penalizes crossovers in recombination-cold regions more heavily than those in hotspots, without requiring an arbitrary maximum number of crossovers.

## **3. Actual Chr19 regression results**

Using our 225 complete SNP triplets surrounding the disputed double crossover:

| Hypothesis                    | Incompatible SNP calls | Inference cost |
| ----------------------------- | ---------------------- | -------------- |
| Single Diane crossover        | 8                      | 21.276         |
| Ray followed by Tom crossover | **0**                  | **11.832**     |

The map-aware algorithm selected the following intervals:

|                         | Ray RP     | Tom RP     |
| ----------------------- | ---------- | ---------- |
| Start position          | 51,377,163 | 51,525,703 |
| End position            | 51,379,893 | 51,530,693 |
| Female genetic distance | 0.317 cM   | 0.293 cM   |
| Male genetic distance   | 0.011 cM   | 0.258 cM   |
| Female/male ratio       | **29.1×**  | 1.13×      |

The Ray crossover is particularly interesting. The female recombination map strongly favors its location compared with the male map.

The two-crossover solution was recovered at all four tested raw-SNP evidence weights: 1.0, 0.5, 0.25 and 0.1.

**The SNP evidence favors the double crossover; the Bhérer map helps localize it.** The map by itself does not favor additional crossover events, nor does it conclusively establish maternal assignment.

## **4. Proposed configuration**

```python
RECOMBINATION_MODE = "bherer_sex_specific"

RECOMBINATION_MAP_PATH = (
    "maps/Refined_EUR_genetic_map_b37"
)

RECOMBINATION_MAP_BUILD = 37
RECOMBINATION_RATE_MULTIPLIER = 1.0
RECOMBINATION_TERMINAL_RATE_CM_MB = None

RAW_GENOTYPE_ERROR_PROB = 0.001
RAW_EVIDENCE_WEIGHT = 0.25
```

Our existing segment discovery thresholds remain unchanged:

```python
HIR_CUTOFF = 1.0
FIR_CUTOFF = 1.0

HIR_SNP_MIN = 75
FIR_SNP_MIN = 75
```

Download and extract the [Bhérer European Build 37 map archive](https://github.com/cbherer/Bherer_etal_SexualDimorphismRecombination/blob/master/Refined_EUR_genetic_map_b37.tar.gz?utm_source=chatgpt.com).

## **5. Running the regression test**

```cmd
python bherer_inference.py --maps maps/Refined_EUR_genetic_map_b37 --raw input/drt.xlsx --siblings Diane Tom Ray --chrom 19 --anchors chr19_regression_anchors.json --start 51136844 --end 51699614
```

Actual test output:

```plaintext
Chr19: 225 markers, 2 event gaps,
       0 incompatible calls

51377163–51379893: Ray maternal
51525703–51530693: Tom maternal

Review written: bherer_inference_review.json
```

All seven automated tests passed.

## **6. Integration status**

The latest source code of your modified chromosome-wide inference engine was not available here, so I implemented this as an independently tested, importable module rather than modifying the upstream Visual Phaser script.

The README documents both integration approaches:

- Replace the existing fixed crossover penalty while retaining the current candidate search.
- Run full raw-SNP-based chromosome-wide inference, allowing discovery of previously undetected RPs.

One important remaining issue is **calibrating the existing genotype-error and segment-disagreement penalties against the new negative-log-probability transition costs**. The existing heuristic penalties should not simply be mixed with the new statistical costs without calibration.

That provided the missing source code. I checked out `clean_dev_rjs` at commit `27dd67f` and integrated the Bhérer maps directly into the existing chromosome-wide inference engine.

**clean_dev_rjs_bherer.patch**

## **Implementation**

Rather than introduce another inference engine, I extended the existing modules:

| File                            | Modification                                                               |
| ------------------------------- | -------------------------------------------------------------------------- |
| `vp_joint_inference.py`         | Map-dependent crossover costs in the forward and backward inference passes |
| `vp_recombination.py`           | Extended the existing Bhérer map loader                                    |
| `vp_rp_priors.py`               | New module for recombination probabilities and candidate bracket scoring   |
| `vp_rp_pipeline.py`             | Integrated map scoring into both inference passes                          |
| `Visual_Phaser.V1.3.3.py`       | Application integration                                                    |
| `VP_configV1.py`                | New configuration options                                                  |
| `tools/infer_rp_chromosomes.py` | Diagnostic command-line options                                            |
| `tests/test_rp_priors.py`       | Seven new tests                                                            |
| `BHERER_INFERENCE_README.md`    | Comprehensive methodology and integration documentation                    |

The repository already contains the combined Bhérer Build 37 archive, so **no additional map download is required**.

## **Configuration**

Enable the new method with:

```python
RP_SET_RULES = 'improved'

RP_TRANSITION_MODE = 'bherer_sex_specific'
RP_BHERER_MAP_PATH = ''
RP_MAP_REFERENCE_CM = 0.01
RP_MAP_MIN_CM = 0.000001
RP_MAP_STRENGTH = 1.0
```

Three transition modes are available:

- `fixed` — existing algorithm, for baseline comparison.
- `bherer_sex_average` — local recombination rates without sex differentiation.
- `bherer_sex_specific` — separate male and female recombination probabilities.

The existing HIR/FIR cM and SNP thresholds remain unchanged.

## **Test results**

Tests passed

# **265**

New test failures

# **0**

Pre-existing failures

# **1**

The one failure is an existing GUI test fixture referencing `workingDirText`. I reproduced it on the unmodified branch.

The actual chromosome-wide decoder also reproduced our Chr19 double-crossover hypothesis when supplied with the expanded raw-SNP candidate grid:

| Sibling | Map-preferred RP interval |
| ------- | ------------------------- |
| Ray     | 51,377,163–51,379,893     |
| Tom     | 51,525,703–51,530,693     |

Both events were recovered with **zero incompatible SNP calls**.

## **Applying the patch**

From your local Visual Phaser repository:

```cmd
git checkout clean_dev_rjs
git apply --check clean_dev_rjs_bherer.patch
git apply clean_dev_rjs_bherer.patch
python -m pytest -q tests
```

I verified that the patch applies cleanly to commit `27dd67f`. I have not pushed changes to GitHub.

**Important:** The production solver now incorporates map-dependent transition probabilities, but it still uses the existing RP candidate grid. Integrating the second, raw-SNP-based RP discovery mechanism into that grid remains the next development step. The new map scoring is ready to evaluate those additional candidates.




