"""Upstream filtered-bar RP selection, with explicit genomic coordinates and kit IDs."""
from collections import Counter
import hashlib
import json

import numpy as np

from .genetics import genetic_position
from .packed import PackedRows


def select_recombination_points(data, siblings, map_bp, map_cm, *, resolution=1,
                                tolerance=250, merge_files=True, true_size=False,
                                assign=True, enabled=True, tolerance_units="kb"):
    """Select supported bar transitions at marker positions, independent of plots.

    Tolerance is a physical distance in kb. Events vote in one anchored group;
    tied kit assignments remain unresolved. The explicit bins mode is retained
    only for inspecting/reproducing historical projects and pinned regressions.
    """
    if resolution <= 0 or tolerance < 0:
        raise ValueError("RESOLUTION must be positive and ARP_TOLERANCE nonnegative")
    if tolerance_units not in ("kb", "bins"):
        raise ValueError("RP tolerance units must be kb or bins")
    tracks = [t for t in data["tracks"].values()
              if all(k in siblings for k in t["pair"]) and t.get("raw_states")]
    end = data["axis"]["end"]
    if not tracks or not enabled:
        return [], [0, end]
    positions = None
    for track in tracks:
        rows = track["raw_states"]
        observed = (rows.coordinates[:, 0] if isinstance(rows, PackedRows)
                    else np.array([p for p, _ in rows]))
        if positions is None:
            positions = observed
        else:
            positions = (np.intersect1d(positions, observed, assume_unique=True) if merge_files
                         else np.union1d(positions, observed))
    if positions is None or len(positions) < 2:
        return [], [0, end]
    sample = positions
    if tolerance_units == "bins":
        res = max(1, min(resolution * 1000, len(positions)))
        div = (len(positions) * 250000000) // (res * int(positions[-1]-positions[0])) if true_size else len(positions) // res
        div = max(1, int(div))
        sample = positions[np.minimum(np.arange(div-1, len(positions)+div-1, div), len(positions)-1)]
    events = []
    for track in tracks:
        bars = np.full(len(sample), "none", dtype=object)
        for kind in ("HIR", "FIR"):
            for segment in track["segments"]:
                if segment["type"] == kind and segment["reported"]:
                    bars[(sample >= segment["start"]) & (sample <= segment["end"])] = kind
        for index in np.flatnonzero(bars[1:] != bars[:-1])+1:
            events.append((int(index), track, str(bars[index-1])+" -> "+str(bars[index])))
    historical = tolerance_units == "bins"
    tol = tolerance * resolution if historical else tolerance * 1000
    retained = [0] if historical else []
    groups = {0: []} if historical else {}
    def nearby(a, b):
        distance = abs(a-b) if historical else abs(int(sample[a])-int(sample[b]))
        return a == b or distance < tol
    for index in sorted({e[0] for e in events}):
        at_index = [e for e in events if e[0] == index]
        nearby_anchor = next((old for old in retained if nearby(index, old)), None)
        if nearby_anchor is None:
            retained.append(index)
            groups[index] = []
            nearby_anchor = index
        groups[nearby_anchor].extend(at_index)
    candidates = []
    for index in (retained[1:] if historical else retained):
        # Zero tolerance still retains the event itself (upstream lost its vote).
        contributing = ([e for e in events if nearby(e[0], index)] if historical else groups[index])
        distinct = {}
        for _, track, _ in contributing:
            distinct.setdefault(track["pair_id"], track)
        votes = Counter(k for t in distinct.values() for k in t["pair"])
        winners = [k for k, n in votes.items() if n == max(votes.values())]
        chosen = winners[0] if assign and len(siblings) > 2 else None
        ambiguity = "tied vote; upstream first-kit choice" if len(winners) > 1 else "upstream kit vote; review required"
        if not historical and len(winners) > 1:
            chosen = None
            ambiguity = "tied vote; kit assignment unresolved"
        lo, hi = int(sample[index-1]), int(sample[index])
        key = [data["axis"]["chromosome"], lo, hi, list(distinct)]
        candidates.append({"id": hashlib.sha256(json.dumps(key).encode()).hexdigest()[:20],
                           "chromosome": data["axis"]["chromosome"],
                           "lower_bp": lo, "upper_bp": hi, "boundary_bp": hi,
                           "lower_cm": genetic_position(lo, map_bp, map_cm),
                           "upper_cm": genetic_position(hi, map_bp, map_cm),
                           "pair_ids": list(distinct), "pairs": [t["pair"] for t in distinct.values()],
                           "candidate_siblings": winners if assign else [], "assigned_kit": chosen,
                           "votes": dict(votes), "evidence": sorted({e[2] for e in contributing}),
                           "auto_boundary": True, "review": "unreviewed",
                           "ambiguity": ambiguity,
                           "grouped_event_bp": sorted({int(sample[e[0]]) for e in contributing}),
                           "tolerance": tolerance, "tolerance_units": tolerance_units})
    return candidates, sorted({0, end} | {c["boundary_bp"] for c in candidates})
