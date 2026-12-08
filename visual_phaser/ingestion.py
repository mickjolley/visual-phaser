"""Local-only kit ingestion. Missing calls are observations, not dropped rows."""
import csv
from collections import Counter
import hashlib
import re
from pathlib import Path

import pandas as pd

KEY = ["rsid", "chromosome", "position"]

# Build 37.1 coordinates in the primary Illumina platform submission, NCBI GEO
# GPL17913 (GenomeBuild/chrom/loc columns), accessed 2026-12-07:
# https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GPL17913
# A small sanity-check catalog, not comprehensive assembly certification.
BUILD37_MARKERS = {"rs3094315": (1, 752566), "rs3131972": (1, 752721)}


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def resolve_file(kit_id, folder, explicit=None):
    if explicit:
        path = Path(explicit)
        if not path.is_absolute():
            path = Path(folder) / path
        if not path.is_file():
            raise ValueError("Kit %s input file does not exist" % kit_id)
        return path
    candidates = []
    for path in Path(folder).iterdir():
        if not path.is_file() or "_raw_dna" not in path.name:
            continue
        prefix = path.name.split("_raw_dna", 1)[0]
        if prefix == kit_id or prefix.endswith("_"+kit_id):
            candidates.append(path)
    if len(candidates) != 1:
        raise ValueError("Kit %s requires exactly one file; found %s. Use KIT_FILES for explicit IDs." % (kit_id, len(candidates)))
    return candidates[0]


def decode_vcf(path, sample=None):
    header, rows = None, []
    with open(path, encoding="utf-8-sig") as stream:
        for line in stream:
            if line.startswith("#CHROM"):
                header = line.lstrip("#").strip().split()
                samples = header[9:]
                if sample is None and len(samples) != 1:
                    raise ValueError("VCF requires one sample or explicit VCF_SAMPLES kit mapping")
                sample = sample or samples[0]
                if sample not in samples:
                    raise ValueError("Selected VCF sample is absent")
                index = header.index(sample)
            elif line.strip() and not line.startswith("#"):
                if header is None:
                    raise ValueError("VCF missing #CHROM header")
                fields = line.rstrip().split()
                if len(fields) <= index:
                    raise ValueError("VCF row missing sample")
                formats = fields[8].split(":")
                values = fields[index].split(":")
                if "GT" not in formats or formats.index("GT") >= len(values):
                    raise ValueError("VCF requires explicit sample GT on every row")
                gt = re.split(r"[/|]", values[formats.index("GT")])
                choices = [fields[3]] + fields[4].split(",")
                # Haploid and polyploid GT are unsupported, never duplicated.
                alleles = ["X", "X"]
                if len(gt) == 2:
                    alleles = [choices[int(g)] if g.isdigit() and int(g) < len(choices)
                               and len(choices[int(g)]) == 1 else "X" for g in gt]
                rows.append([fields[2] if fields[2] != "." else fields[0] + ":" + fields[1],
                             fields[0], fields[1]] + alleles)
    if header is None:
        raise ValueError("VCF missing #CHROM header")
    return pd.DataFrame(rows, columns=KEY + ["allele1", "allele2"])


def read_table(path, sample=None):
    comments, data = [], []
    with open(path, encoding="utf-8-sig") as stream:
        for line in stream:
            if line.startswith("#"):
                comments.append(line.strip())
            elif line.strip():
                data.append(line)
    if str(path).lower().endswith(".vcf") or any("fileformat=VCF" in c for c in comments):
        return decode_vcf(path, sample), comments
    if not data:
        raise ValueError("Empty DNA file")
    sep = "\t" if "\t" in data[0] else ","
    rows = list(csv.reader(data, delimiter=sep))
    first = [x.strip().lower().lstrip("#") for x in rows[0]]
    aliases = {"rsid": ["rsid", "rs#", "snp", "snp_id"],
               "chromosome": ["chromosome", "chrom", "chr"],
               "position": ["position", "pos"], "allele1": ["allele1"],
               "allele2": ["allele2"], "genotype": ["result", "genotype", "alleles", "allele_pair"]}
    names = {name: next((first.index(a) for a in names if a in first), None)
             for name, names in aliases.items()}
    if all(names[k] is not None for k in KEY):
        rows = rows[1:]
    elif len(first) >= 4 and (first[0].startswith("rs") or first[1].replace("chr", "").isdigit()):
        names.update(dict(zip(KEY, range(3))))
        names.update({"allele1": 3, "allele2": 4} if len(first) >= 5 else {"genotype": 3})
    else:
        raise ValueError("Unrecognized DNA headers")
    decoded = []
    for row in rows:
        def value(name):
            i = names[name]
            return row[i].strip() if i is not None and i < len(row) else ""
        if names["genotype"] is not None:
            genotype = re.sub(r"[ /|]", "", value("genotype").upper())
            alleles = list(genotype) if len(genotype) == 2 else ["X", "X"]
        else:
            alleles = [value("allele1"), value("allele2")]
        decoded.append([value(k) for k in KEY] + alleles)
    return pd.DataFrame(decoded, columns=KEY + ["allele1", "allele2"]), comments


def normalize(frame, no_call="X", conflict_policy="reject"):
    if conflict_policy not in ("reject", "unknown"):
        raise ValueError("DUPLICATE_POLICY must be reject or unknown")
    frame = frame.copy()
    chrom = frame.chromosome.astype(str).str.strip().str.upper().str.replace("CHR", "", regex=False)
    frame["chromosome"] = pd.to_numeric(chrom.replace({"X": "23", "XY": "23"}), errors="coerce")
    frame["position"] = pd.to_numeric(frame.position, errors="coerce")
    frame = frame.dropna(subset=["chromosome", "position"])
    frame = frame[frame.chromosome.between(1, 23) & (frame.position > 0)]
    if ((frame.position % 1 != 0) | (frame.chromosome % 1 != 0)).any():
        raise ValueError("Nonintegral genomic coordinates")
    frame[["chromosome", "position"]] = frame[["chromosome", "position"]].astype("int64")
    for col in ("allele1", "allele2"):
        frame[col] = frame[col].fillna("").astype(str).str.strip().str.upper()
        frame.loc[~frame[col].isin(list("ACGT")), col] = no_call
    # Canonical allele order allows AG and GA duplicate rows to agree.
    alleles = frame[["allele1", "allele2"]].to_numpy()
    alleles.sort(axis=1)
    frame[["allele1", "allele2"]] = alleles
    frame["rsid"] = frame.rsid.astype(str).str.strip()
    unique = frame.drop_duplicates(KEY + ["allele1", "allele2"])
    if unique[KEY].drop_duplicates().duplicated(["rsid", "chromosome"], keep=False).any():
        raise ValueError("Marker ID has conflicting coordinates")
    # Vendor exports may list rsID aliases for the same locus. Collapse only
    # agreeing calls, deterministically; conflicting locus evidence is rejected.
    locus = ["chromosome", "position"]
    original_count = len(unique)
    resolution_log, discarded = [], []
    duplicated = unique[unique.duplicated(locus, keep=False)]
    for (chrom, bp), group in duplicated.groupby(locus):
        complete = group[(group.allele1 != no_call) & (group.allele2 != no_call)]
        called = complete[["allele1", "allele2"]].drop_duplicates()
        incomplete = group[(group.allele1 == no_call) | (group.allele2 == no_call)]
        if len(called) == 1 and not incomplete.empty:
            supported = Counter(called.iloc[0].tolist())
            # A partial call may be ignored only when its observed alleles do
            # not contradict the complete call. No missing allele is filled in.
            compatible = all(not (Counter(a for a in row if a != no_call) - supported)
                             for row in incomplete[["allele1", "allele2"]].itertuples(index=False, name=None))
            if compatible:
                discarded.extend(incomplete.index.tolist())
                resolution_log.append({"chromosome": int(chrom), "bp": int(bp),
                                       "retained_marker_ids": sorted(set(complete.rsid)),
                                       "discarded_marker_ids": sorted(set(incomplete.rsid)),
                                       "reason": "duplicate lacks a complete call; retain existing unambiguous SNP observation once"})
        elif complete.empty:
            # Multiple partial/missing calls do not establish a diploid genotype.
            unique.loc[group.index, ["allele1", "allele2"]] = no_call
            resolution_log.append({"chromosome": int(chrom), "bp": int(bp),
                                   "marker_ids": sorted(set(group.rsid)),
                                   "reason": "all duplicate observations incomplete; locus remains UNKNOWN"})
    if discarded:
        unique = unique.drop(index=discarded)
    if conflict_policy == "reject" and unique.duplicated(KEY, keep=False).any():
        raise ValueError("Conflicting duplicate marker calls")
    duplicated = unique[unique.duplicated(locus, keep=False)]
    conflict_log = []
    if not duplicated.empty:
        conflicts = duplicated.groupby(locus)[["allele1", "allele2"]].nunique().gt(1).any(axis=1)
        if conflicts.any():
            if conflict_policy == "reject":
                raise ValueError("Conflicting calls across marker aliases at %s positions" % int(conflicts.sum()))
            for (chrom, bp), is_conflict in conflicts.items():
                if not is_conflict:
                    continue
                mask = (unique.chromosome == chrom) & (unique.position == bp)
                conflict_log.append({"chromosome": int(chrom), "bp": int(bp),
                                     "marker_ids": sorted(set(unique.loc[mask, "rsid"])),
                                     "policy": "UNKNOWN; all conflicting observations rejected"})
                unique.loc[mask, ["allele1", "allele2"]] = no_call
    unique = unique.sort_values("rsid").drop_duplicates(locus)
    result = unique.sort_values(["chromosome", "position"]).reset_index(drop=True)
    result.attrs["alias_rows_collapsed"] = original_count-len(result)
    result.attrs["duplicate_conflicts"] = conflict_log
    result.attrs["duplicate_resolution_log"] = resolution_log
    return result


def validate_build(comments, frame, declared=None, markers=None):
    found = set()
    for line in comments:
        for pattern in (r"(?:build|assembly|reference)[^\n]*?(?:GRCh|hg)?[ _:=/-]*(37|38|19)\b", r"GRCh(37|38)\b", r"hg(19|38)\b"):
            for match in re.findall(pattern, line, re.I):
                found.add("GRCh37" if match in ("37", "19") else "GRCh38")
    if declared:
        if declared not in ("GRCh37", "GRCh38"):
            raise ValueError("INPUT_BUILD must use GRCh37 or GRCh38")
        found.add(declared)
    if found != {"GRCh37"}:
        raise ValueError("Input assembly must be verified GRCh37; supply metadata or explicit INPUT_BUILD after verification")
    checked = 0
    trusted = dict(BUILD37_MARKERS)
    for rsid, reference in (markers or {}).items():
        if rsid in trusted and tuple(reference) != trusted[rsid]:
            raise ValueError("Cannot override a bundled verified build marker: " + rsid)
        trusted[rsid] = reference
    for rsid, reference in trusted.items():
        group = frame[frame.rsid == rsid]
        if not group.empty:
            chrom, bp = reference
            if not ((group.chromosome == chrom) & (group.position == bp)).all():
                raise ValueError("Build-specific marker disagrees: " + rsid)
            checked += 1
    return {"assembly": "GRCh37", "metadata": sorted(found), "verified_markers": checked,
            "strand": "as supplied; no inferred flips; palindromic sites unresolved"}


def load_kit(kit_id, folder, no_call="X", explicit=None, sample=None, declared=None, markers=None,
             require_build=True, conflict_policy="reject"):
    path = resolve_file(kit_id, folder, explicit)
    raw, comments = read_table(path, sample)
    frame = normalize(raw, no_call, conflict_policy)
    build = validate_build(comments, frame, declared, markers) if require_build else {}
    return frame, {"id": kit_id, "sha256": sha256(path), "build": build,
                   "alias_rows_collapsed": frame.attrs.get("alias_rows_collapsed", 0),
                   "duplicate_conflicts": frame.attrs.get("duplicate_conflicts", []),
                   "duplicate_resolution_log": frame.attrs.get("duplicate_resolution_log", [])}


def merge_pair(left, right, chrom):
    a, b = (df[df.chromosome == chrom] for df in (left, right))
    if a.empty or b.empty:
        return pd.DataFrame(), "NO_DATA"
    joined = a.merge(b, on=KEY, suffixes=("_1", "_2"), validate="one_to_one")
    return joined.sort_values("position").reset_index(drop=True), "INSUFFICIENT_OVERLAP" if joined.empty else "OK"
