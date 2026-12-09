"""Observed IBS evidence, conservative repair and inspectable genomic candidates."""
from collections import Counter
import hashlib
import json

import numpy as np
import pandas as pd

TABLE_COLUMNS = ["Chr", "Start Mb", "Finish Mb", "No. SNPs", "Length (cM)"]


def classify(a, b, c, d, no_call="X"):
    a, b, c, d = (np.asarray(x) for x in (a, b, c, d))
    unknown = np.zeros(a.shape, dtype=bool)
    for allele in (a, b, c, d):
        unknown |= ~np.isin(allele, ["A", "C", "G", "T"])
        unknown |= allele == no_call
    full = ((a == c) & (b == d)) | ((a == d) & (b == c))
    any_shared = (a == c) | (a == d) | (b == c) | (b == d)
    out = np.full(a.shape, "crimson", dtype=object)
    out[any_shared] = "yellow"
    out[full] = "limegreen"
    out[unknown] = "grey"
    return out


def validate_map(positions, cms):
    p, cm = np.asarray(positions), np.asarray(cms)
    if (len(p) < 2 or len(p) != len(cm) or not np.isfinite(p).all()
            or not np.isfinite(cm).all() or (np.diff(p) <= 0).any()
            or (np.diff(cm) < 0).any()):
        raise ValueError("Genetic map must have unique increasing bp and nondecreasing finite cM")


def genetic_position(bp, positions, cms):
    if len(positions) < 2 or bp < positions[0] or bp > positions[-1]:
        return None
    return float(np.interp(bp, positions, cms))


def repair(frame, flank, mm_kb, audit=True):
    """Use original observations on symmetric flanks; never repair UNKNOWN."""
    result = frame.copy()
    states, positions = frame["match"].to_numpy(), frame["position"].to_numpy()
    updated = states.copy()
    paired_repairs = set()
    n = max(1, flank // 2)
    for i in range(n, len(states) - n):
        if states[i] in ("crimson", "yellow") and (
            np.all(states[i-n:i] == "limegreen") and np.all(states[i+1:i+n+1] == "limegreen")
            and positions[i+n] - positions[i-n] <= mm_kb * 1000
        ):
            updated[i] = "limegreen"
    # Two sparse conflicts can block each other's single-call FIR repair.
    # Work from original informative observations, never from repaired calls:
    # only a group of exactly two conflicts within one flank window qualifies,
    # with a full green flank outside BOTH ends and a bounded physical span.
    informative = np.flatnonzero(states != "grey")
    known = states[informative]
    conflicts = np.flatnonzero(np.isin(known, ["crimson", "yellow"]))
    groups = np.split(conflicts, np.flatnonzero(np.diff(conflicts) > n) + 1)
    for group in groups:
        if len(group) != 2:
            continue
        left, right = int(group[0]), int(group[1])
        if (left < n or right + n >= len(known)
                or not np.all(known[left-n:left] == "limegreen")
                or not np.all(known[right+1:right+n+1] == "limegreen")
                or positions[informative[right+n]] - positions[informative[left-n]] > mm_kb * 1000):
            continue
        for i in informative[group]:
            updated[i] = "limegreen"
            paired_repairs.add(int(i))
    bad = np.flatnonzero(states == "crimson")
    for j, i in enumerate(bad):
        left = j == 0 or positions[i] - positions[bad[j-1]] > mm_kb * 1000
        right = j == len(bad)-1 or positions[bad[j+1]] - positions[i] > mm_kb * 1000
        if (updated[i] == "crimson" and left and right and 0 < i < len(states)-1
                and states[i-1] in ("yellow", "limegreen")
                and states[i+1] in ("yellow", "limegreen")
                and positions[i+1] - positions[i-1] <= mm_kb * 1000):
            updated[i] = "yellow"
    result["raw_match"] = states
    result["match"] = updated
    log = [{"bp": int(positions[i]), "before": str(states[i]), "after": str(updated[i]),
            "rule": ("paired-conflicts-FIR-flanks" if i in paired_repairs else
                     "symmetric-FIR-flanks" if updated[i] == "limegreen" else "isolated-mismatch"),
            "reason": "observed flanks within MM_DIST; inference, not observed IBD"}
           for i in (np.flatnonzero(states != updated) if audit else [])]
    return result, log


def scan(frame, chrom, hir_cutoff, fir_cutoff, hir_min, fir_min, mm_kb, positions, cms):
    """Strict > cutoffs; <= MM_DIST terminates at last support before first conflict.

    UNKNOWN observations are ignored: they neither split segments nor count as
    matching support, resolve a pending conflict, or extend an endpoint.
    More than HIR_SNP_MIN matching observations (at least two) after a conflict
    establish recovery, so a later conflict cannot erase that supported run.
    A single conflict may be bridged when
    evidence resumes; two conflicts <= MM_DIST apart terminate at the support
    before the first conflict. Keep all candidates before reporting cutoffs.
    """
    if len(positions):
        validate_map(positions, cms)
    bp = frame["position"].to_numpy()
    state = frame["match"].to_numpy()
    if len(bp) and (np.diff(bp) <= 0).any():
        raise ValueError("Comparison positions must be unique and increasing")
    evidence = []

    def emit(kind, indices, bridges):
        if not indices:
            return
        start, end = int(bp[indices[0]]), int(bp[indices[-1]])
        lo, hi = genetic_position(start, positions, cms), genetic_position(end, positions, cms)
        gaps = np.diff(bp[indices])
        gap_cm = None
        if len(gaps) and lo is not None and hi is not None:
            gap_cm = float(np.max(np.diff(np.interp(bp[indices], positions, cms))))
        evidence.append({"type": kind, "chromosome": int(chrom), "start": start, "end": end,
                         "snps": len(indices), "cm": None if lo is None or hi is None else hi - lo,
                         "max_gap_bp": int(max(gaps, default=0)),
                         "max_gap_cm": gap_cm,
                         "density_per_mb": len(indices) * 1e6 / max(1, end-start),
                         "inferred_bridges": bridges})

    # FIR has no mismatch bridge.
    current = []
    for i, s in enumerate(state):
        if s == "grey":
            continue
        if s == "limegreen":
            current.append(i)
        else:
            emit("FIR", current, [])
            current = []
    emit("FIR", current, [])

    current, pending, before, bridges = [], None, None, []
    informative = np.flatnonzero(state != "grey")
    previous = None
    for i in informative:
        s = state[i]
        if s in ("yellow", "limegreen"):
            if pending is not None and current and previous is not None and state[previous] == "crimson":
                bridges.append({"start": int(bp[current[-1]]), "end": int(bp[i]),
                                "conflict_bp": int(bp[pending])})
            current.append(i)
            if pending is not None:
                assert before is not None
                if len(current) - before > max(1, hir_min):
                    if bridges and bridges[-1]["conflict_bp"] == int(bp[pending]):
                        bridges[-1]["recovery_support_snps"] = len(current) - before
                    pending, before = None, None
        elif current:
            if pending is not None and bp[i] - bp[pending] <= mm_kb * 1000:
                assert before is not None
                emit("HIR", current[:before], [b for b in bridges if b["end"] <= bp[current[before-1]]])
                current, pending, before, bridges = [], None, None, []
            else:
                pending, before = i, len(current)
        previous = i
    if pending is not None and len(informative) and state[informative[-1]] == "crimson":
        assert before is not None
        emit("HIR", current[:before], [b for b in bridges if b["end"] <= bp[current[before-1]]])
    else:
        emit("HIR", current, bridges)

    tables = []
    for kind, cutoff, minimum in (("HIR", hir_cutoff, hir_min), ("FIR", fir_cutoff, fir_min)):
        tables.append(pd.DataFrame([
            {"Chr": chrom, "Start Mb": s["start"], "Finish Mb": s["end"],
             "No. SNPs": s["snps"], "Length (cM)": s["cm"]}
            for s in evidence if s["type"] == kind and s["cm"] is not None
            and s["cm"] > cutoff and s["snps"] > minimum
        ], columns=TABLE_COLUMNS))
    return tables[0], tables[1], evidence


def pair_id(pair):
    return hashlib.sha256(json.dumps(sorted(pair), ensure_ascii=True).encode()).hexdigest()[:20]


def transitions(frame, pair, chrom, map_bp, map_cm):
    """Each transition is an uncertain interval; unknown gaps stay ambiguous."""
    rows = []
    states = frame["match"].tolist()
    bp = frame["position"].tolist()
    last = None
    unknown = False
    for i, state in enumerate(states):
        if state == "grey":
            unknown = True
            continue
        if last is not None and state != states[last]:
            lo, hi = int(bp[last]), int(bp[i])
            key = [chrom, pair_id(pair), lo, hi, states[last], state]
            rows.append({"id": hashlib.sha256(json.dumps(key).encode()).hexdigest()[:20],
                         "chromosome": chrom, "lower_bp": lo, "upper_bp": hi,
                         "lower_cm": genetic_position(lo, map_bp, map_cm),
                         "upper_cm": genetic_position(hi, map_bp, map_cm),
                         "pair_ids": [pair_id(pair)], "pairs": [list(pair)],
                         "candidate_siblings": list(pair), "evidence": [states[last], state],
                         "ambiguity": "unknown gap" if unknown else "pair transition; sibling unresolved",
                         "review": "unreviewed"})
        last, unknown = i, False
    return rows


def segment_candidates(frame, evidence, pair, chrom, map_bp, map_cm, minimum_support=75):
    """Suggest stable segment edges, not ordinary per-marker IBS fluctuations.

    Short intervals remain in evidence regardless of this stability threshold.
    No cM reporting cutoff is imposed on candidate edges. Segment endpoints at
    the edge of coverage are not classified as recombination events.
    """
    if minimum_support < 2:
        raise ValueError("RP_MIN_SNPS must be at least 2; isolated IBS states are not crossovers")
    positions = frame.position.to_numpy()
    states = frame["match"].to_numpy()
    informative = np.flatnonzero(states != "grey")
    candidates = []
    for segment in evidence:
        if segment["snps"] < minimum_support:
            continue
        for side, bp in (("start", segment["start"]), ("end", segment["end"])):
            i = int(np.searchsorted(positions, bp))
            slot = int(np.searchsorted(informative, i, side="left"))-1 if side == "start" else int(np.searchsorted(informative, i, side="right"))
            if slot < 0 or slot >= len(informative):
                continue
            neighbor = int(informative[slot])
            coverage_gap = abs(neighbor-i) > 1
            lo, hi = sorted((int(bp), int(positions[neighbor])))
            if lo == hi:
                continue
            event = segment["type"] + " " + side
            key = [chrom, pair_id(pair), lo, hi, event]
            candidates.append({"id": hashlib.sha256(json.dumps(key).encode()).hexdigest()[:20],
                               "chromosome": chrom, "lower_bp": lo, "upper_bp": hi,
                               "lower_cm": genetic_position(lo, map_bp, map_cm),
                               "upper_cm": genetic_position(hi, map_bp, map_cm),
                               "pair_ids": [pair_id(pair)], "pairs": [list(pair)],
                               "candidate_siblings": list(pair), "evidence": [event],
                               "support_snps": segment["snps"],
                               "auto_boundary": not coverage_gap,
                               "ambiguity": "unknown gap; coverage boundary requires review" if coverage_gap else "segment boundary; review, not proof of recombination",
                               "review": "unreviewed"})
    return candidates


def group_candidates(candidates):
    """Group identical uncertainty intervals only; retain all competing siblings."""
    grouped = {}
    for c in candidates:
        key = (c["chromosome"], c["lower_bp"], c["upper_bp"], tuple(c["evidence"]))
        if key not in grouped:
            grouped[key] = dict(c, pair_ids=list(c["pair_ids"]), pairs=list(c["pairs"]))
            grouped[key]["auto_boundary"] = c.get("auto_boundary", "unknown gap" not in c["ambiguity"])
            grouped[key]["uncertainty_reasons"] = [c["ambiguity"]]
        else:
            g = grouped[key]
            g["auto_boundary"] = g["auto_boundary"] and c.get("auto_boundary", "unknown gap" not in c["ambiguity"])
            if c["ambiguity"] not in g["uncertainty_reasons"]:
                g["uncertainty_reasons"].append(c["ambiguity"])
            if "support_snps" in c:
                g["support_snps"] = max(g.get("support_snps", 0), c["support_snps"])
            for pid, pair in zip(c["pair_ids"], c["pairs"]):
                if pid not in g["pair_ids"]:
                    g["pair_ids"].append(pid)
                    g["pairs"].append(pair)
    for g in grouped.values():
        votes = Counter(s for pair in g["pairs"] for s in pair)
        g["candidate_siblings"] = sorted(s for s, n in votes.items() if n == max(votes.values()))
        g["votes"] = dict(votes)
        g["ambiguity"] = "tie" if len(g["candidate_siblings"]) > 1 else "suggestion; manual review required"
        if not g["auto_boundary"]:
            g["ambiguity"] = "unknown gap; " + g["ambiguity"]
    return sorted(grouped.values(), key=lambda c: (c["chromosome"], c["lower_bp"], c["upper_bp"]))
