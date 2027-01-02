"""Conservative named-grandparent refinement on existing phase columns.

The checker remains read-only. This module plans provisional fills and review
findings, then writes only approved blank-cell edits to a separate XLSX.
No RP columns or populated assignments are changed automatically.
"""
from dataclasses import dataclass, replace
from typing import List, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from .visual_phasing_checker import SNPMarker
from itertools import combinations, product
from pathlib import Path
from copy import deepcopy
import os
import sys
import shutil
import zipfile
import xml.etree.ElementTree as ET

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from vp_workbook import q, child, sheets, serialize, write_archive
from vp_rp_priors import TransitionPrior, relative_switch_cost


@dataclass(frozen=True)
class Fill:
    sheet: str
    address: str
    label: str
    color: str
    fill_id: int
    margin: float


def font_confidence(cell, theme):
    """Explicit black (including theme black) is strong; other colors soft.

    A missing/automatic font is not independently verified evidence.
    """
    from openpyxl.styles.colors import COLOR_INDEX
    color = cell.font.color
    if color is None or color.type == 'auto':
        return 'unverified'
    if color.type == 'rgb':
        rgb = color.rgb
    elif color.type == 'theme' and 0 <= color.theme < len(theme):
        rgb = theme[color.theme]
    elif color.type == 'indexed' and 0 <= color.indexed < len(COLOR_INDEX):
        rgb = COLOR_INDEX[color.indexed]
    else:
        rgb = None
    return 'high' if isinstance(rgb, str) and rgb[-6:].upper() == '000000' and not color.tint else 'provisional'


def decoded_margins(emissions, edges):
    """Exact forward/backward scores for all states and boundary alternatives."""
    forward = [emissions[0]]
    for edge, emission in zip(edges, emissions[1:]):
        forward.append((forward[-1][:, None] + edge).min(axis=0) + emission)
    backward = [np.zeros_like(layer) for layer in forward]
    backward[-1] = np.zeros_like(forward[-1])
    for i in range(len(edges)-1, -1, -1):
        backward[i] = (edges[i] + emissions[i+1] + backward[i+1]).min(axis=1)
    score = float(forward[-1].min())
    return score, np.stack(forward)+np.stack(backward)-score, forward, backward


class TransitionEdges:
    """Lazy matrices: interval subdivision must not multiply matrix memory."""

    def __init__(self, specs, base, maternal, paternal, changed_sibling, names):
        self.specs=specs
        self.base=base
        self.maternal=maternal
        self.paternal=paternal
        self.changed_sibling=changed_sibling
        self.names=names

    def __len__(self):
        return len(self.specs)

    def __getitem__(self, index):
        weights,expected=self.specs[index]
        edge=self.base if weights is None else weights[0]*self.maternal+weights[1]*self.paternal
        if expected:
            flags=np.array([name in expected for name in self.names])
            edge=edge+.25*np.count_nonzero(self.changed_sibling!=flags,axis=2)
        return edge


def plan_sheet(view, layout, end, palette, cores, tables, markers, states, result,
               prior, *, allow_fills=True, cousin_evidence=None, relative_evidence=None):
    """Score named states without complementing a parental bit vector.

    A sensitivity run ignores weak absence and map/RP-label preferences,
    and halves the relative cousin penalty. Auto-fills need a unique,
    well-separated color in both runs and in every inference interval,
    independent local positive table, raw, or absolute cousin evidence,
    and a stable mapped core. Populated cells are always review only.
    """
    # Avoid a circular import when the checker is run as a standalone script.
    try:
        from .visual_phasing_checker import (SIDES, clean, gp_name, IGNORE, parse_rp,
            merge_bp_intervals, snp_genotype_cost, state_pattern, fit_snp_path)
    except ImportError:
        from visual_phasing_checker import (SIDES, clean, gp_name, IGNORE, parse_rp,
            merge_bp_intervals, snp_genotype_cost, state_pattern, fit_snp_path)
    cousin_evidence = cousin_evidence or {}
    relative_evidence = relative_evidence or {}
    n = len(layout.names)
    ws = view.ws
    if n > 5:
        result.add('INFO','REFINE_SIZE_LIMIT',ws.title,'','Named exact refinement supports 2–5 siblings; ordinary checks still ran.')
        return []
    # Splitting ignored and unmapped boundaries avoids extrapolating through
    # uncertain regions or overriding the user's Ignore convention.
    coremap = {c.column:c for c in cores}
    if not coremap:
        result.add('INFO','REFINE_NO_MAP',ws.title,'','No mapped cores; no automatic fills.')
        return []
    if tables.problems:
        result.add('INFO','REFINE_TABLE_REVIEW',ws.title,'','Malformed sibling tables; automatic fills disabled.')
    if not allow_fills:
        result.add('INFO','REFINE_INPUT_REVIEW',ws.title,'','Layout, palette or numeric coordinate mapping requires review; automatic fills disabled.')
    side_colors = [tuple(sorted(palette.sides[side])) for side in SIDES]
    bits = np.array(list(product((0,1), repeat=2*n)), dtype=np.int8)
    choices = [side_colors[i%2] for i in range(2*n)]
    color_states = [tuple(choices[i][k] for i,k in enumerate(b)) for b in bits]
    signatures = [state_pattern(s) for s in color_states]
    pairs = list(combinations(range(n),2))
    pred = {(layout.names[a],layout.names[b]):
            (bits[:,2*a] == bits[:,2*b]).astype(int)+(bits[:,2*a+1] == bits[:,2*b+1])
            for a,b in pairs}
    flips = bits[:,None,:]!=bits[None,:,:]
    maternal = flips[:,:,::2].sum(axis=2)
    paternal = flips[:,:,1::2].sum(axis=2)
    changed_sibling = flips[:,:,::2] | flips[:,:,1::2]
    base_edge = maternal + paternal
    by_kind={}
    for seg in tables.segments:
        by_kind.setdefault((seg.pair,seg.kind),[]).append((seg.start,seg.end))
    by_kind={k:merge_bp_intervals(v) for k,v in by_kind.items()}
    def fraction(pair,kind,core):
        return sum(max(0,min(core.end,b)-max(core.start,a)+1) for a,b in by_kind.get((pair,kind),[]))/(core.end-core.start+1)
    # Existing palette donors establish the exact original fill ID; only
    # explicit solid recognized fills are candidates.
    donors={}
    for _,side,row in layout.tracks:
        for col in range(layout.first_col,end+1):
            c=view.cell(row,col); color=view.color(row,col)
            if color in palette.sides[side] and c._style is not None and gp_name(c.value)==palette.labels[color]:
                donors.setdefault(color,c._style.fillId)
    # A color can also be learned on another worksheet. The caller passes
    # only local donors here, so absence of a style blocks the write.
    mapped=sorted(coremap)
    runs=[]
    for col in mapped:
        prev=runs[-1][-1] if runs else None
        if prev is None or col!=prev+1 or IGNORE.fullmatch(clean(ws.cell(layout.rp_row,prev).value)) or IGNORE.fullmatch(clean(ws.cell(layout.rp_row+1,prev).value)):
            runs.append([])
        runs[-1].append(col)

    maps=prior.load()
    fills=[]
    for run in runs:
        full=[]; conservative=[]; independent=[]; local_data=[]; evidence=[]; raw_local=[]; used_map=0
        # Decode at accepted cousin endpoints in memory only; the workbook's
        # RP columns and original coordinate map remain unchanged.
        atoms = []
        block_nodes = {}
        for col in run:
            parent = coremap[col]
            cuts = {parent.start, parent.end+1}
            # A broad GP couple/all-four declaration has no absolute
            # information. Only actual relative overlaps from it need cuts.
            informative = [m for m in cousin_evidence.get(col, ())
                           if not any(set(colors)<=m.colors for colors in side_colors)]
            for match in (*informative, *relative_evidence.get(col, ())):
                if match.start <= parent.end and match.end >= parent.start:
                    cuts.update((max(parent.start, match.start), min(parent.end, match.end)+1))
            cuts = sorted(cuts)
            block_nodes[col] = list(range(len(atoms), len(atoms)+len(cuts)-1))
            atoms.extend(replace(parent,start=a,end=b-1) for a,b in zip(cuts,cuts[1:]))
        active_matches = []
        for core in atoms:
            col=core.column
            parent=coremap[col]
            weight_fraction=(core.end-core.start+1)/(parent.end-parent.start+1)
            size=(core.end-core.start+1)/750000.0
            workbook=np.zeros(len(bits)); weak=np.zeros(len(bits))
            observed=[]
            for i,(name,side,row) in enumerate(layout.tracks):
                cell=view.cell(row,col)
                color=states.get((name,side,col))
                # Do not credit an unrecognized text or contradictory colors
                # as an independently confirmed assignment.
                if color is not None and gp_name(cell.value) not in ('',palette.labels[color]):
                    color=None
                confidence=font_confidence(cell,view.theme)
                if color is not None:
                    wrong=bits[:,i]!=choices[i].index(color)
                    weight=8.0 if confidence=='high' and gp_name(cell.value) else 2.0
                    workbook+=weight_fraction*weight*wrong
                    weak+=weight_fraction*(weight if weight==8.0 else 0.5)*wrong
                observed.append((color,confidence,cell))
            strong=np.zeros(len(bits)); absence=np.zeros(len(bits))
            supported=set()
            for pair,values in pred.items():
                fir=fraction(pair,'FIR',core); match=fraction(pair,'MATCH',core)
                if fir>=.85:
                    strong+=4.0*size*(values!=2); supported.update(pair)
                elif match>=.85:
                    # Absence of called FIR is not proof of exactly HIR.
                    strong+=0.5*size*(values==0); supported.update(pair)
                    if (pair,'FIR') in tables.present and fir<=.15:
                        strong+=0.5*size*(values==2)
                elif (pair,'MATCH') in tables.present and max(fir,match)<=.15:
                    absence+=0.05*size*(values!=0)
            # Absolute evidence applies only inside the accepted interval.
            # Duplicate votes and the MATCH/FIR overlap do not multiply it.
            active = [m for m in cousin_evidence.get(col, ())
                      if m.start <= core.start and core.end <= m.end]
            active_matches.append(active)
            seen_cousin_constraints = set()
            for match in active:
                key = (match.sibling, match.colors)
                if key in seen_cousin_constraints:
                    continue
                seen_cousin_constraints.add(key)
                idx = layout.names.index(match.sibling)*2
                compatible = np.array([bool(match.colors.intersection(s[idx:idx+2]))
                                       for s in color_states])
                strong += 4.0 * weight_fraction * (~compatible)
                if not compatible.all():
                    supported.add(match.sibling)
            # Relative evidence: same-side overlapping match to the same
            # cousin. This assumes a common related homolog, not confirmed
            # triangulation. Weaken it in sensitivity; never use it alone
            # as permission to fill a blank.
            relative=np.zeros(len(bits))
            seen_relative=set()
            for match in relative_evidence.get(col, ()):
                if not (match.start <= core.start and core.end <= match.end):
                    continue
                key=(match.pair,match.side)
                if key in seen_relative:
                    continue
                seen_relative.add(key)
                i,j=(layout.names.index(name)*2+SIDES.index(match.side) for name in match.pair)
                relative += 2.0*weight_fraction*(bits[:,i]!=bits[:,j])
            local_markers=[m for m in markers if core.start<=m.position<=core.end]
            raw_local.append(local_markers)
            calls=[m.calls for m in local_markers]
            if calls:
                # Reuse the checker's actual multi-sibling genotype cost.
                from collections import Counter
                counts=Counter(calls)
                gc={s:sum(snp_genotype_cost(s,c)*k for c,k in counts.items()) for s in set(signatures)}
                raw=np.array([gc[s] for s in signatures],dtype=float)*.4
                strong+=raw
                supported.update(layout.names)
            full.append(workbook+strong+absence+relative)
            conservative.append(weak+strong+0.5*relative)
            independent.append(strong)
            evidence.append(observed)
            local_data.append(supported)
        edge_specs=[]
        for left,right in zip(atoms,atoms[1:]):
            internal=left.column==right.column
            expected,problem=(set(),None) if internal else parse_rp(ws.cell(layout.rp_row,left.column).value,layout.names)
            weights=None
            # An internal segment endpoint does not give an exact crossover
            # position. Use adjacent atom centers as an approximate transition
            # window, rather than a one-bp inter-atom gap.
            a,b=((left.start+left.end)//2,(right.start+right.end)//2) if internal else (left.end,right.start)
            if prior.mode!='fixed' and a<b:
                distances=[]
                for series in prior.series:
                    bp,cm=maps[series][left.chromosome]
                    if a<bp[0] or b>bp[-1]:
                        break
                    distances.append(float(np.interp(b,bp,cm)-np.interp(a,bp,cm)))
                if len(distances)==2:
                    weights=[relative_switch_cost(d,prior)[0] for d in distances]
                    used_map+=1
            edge_specs.append((weights,expected if not problem else None))
        edges=TransitionEdges(edge_specs,base_edge,maternal,paternal,changed_sibling,layout.names)
        alt_edges=[base_edge]*len(edges)
        score,margins,fwd,bwd=decoded_margins(full,edges)
        score2,alts,_,_=decoded_margins(conservative,alt_edges)
        result.notes.append('  {} {}–{}: {} named states; {} inference intervals ({} original cores); map-weighted boundaries={}; objective {:.3f}; sensitivity {:.3f}.'.format(
            ws.title,ws.cell(layout.rp_row,run[0]).column_letter,ws.cell(layout.rp_row,run[-1]).column_letter,len(bits),len(atoms),len(run),used_map,score,score2))
        # A workbook cell is still a whole-core assignment. Require the
        # same uniquely supported color across ALL atoms in both models.
        def choice_at(j,i):
            opts=[[float(arr[bits[:,i]==k].min()) for k in (0,1)]
                  for arr in (margins[j],alts[j])]
            best=[int(np.argmin(o)) for o in opts]
            gap=min(abs(o[0]-o[1]) for o in opts)
            return (best[0],gap) if best[0]==best[1] and gap>=.25 else (None,gap)

        conflicts=[]
        for j,core in enumerate(atoms):
            conflict=independent[j].min()>1e-8
            for match in active_matches[j]:
                idx=layout.names.index(match.sibling)*2
                relevant=[i for i in (idx,idx+1) if match.colors.intersection(choices[i])]
                if relevant and all(evidence[j][i][0] is not None
                    and evidence[j][i][1]=='high' and clean(evidence[j][i][2].value)
                    and evidence[j][i][0] not in match.colors for i in relevant):
                    conflict=True
            for i,(color,confidence,cell) in enumerate(evidence[j]):
                if color is not None and confidence=='high' and clean(cell.value):
                    if margins[j][bits[:,i]==choices[i].index(color)].min()>1e-8:
                        conflict=True
            conflicts.append(conflict)

        for col in run:
            nodes=block_nodes[col]
            for i,(name,side,row) in enumerate(layout.tracks):
                color,confidence,cell=evidence[nodes[0]][i]
                decisions=[choice_at(j,i) for j in nodes]
                selected={k for k,_ in decisions}
                # Report a switch only if BOTH adjacent interval states are
                # independently preferred by both decoders and at least one
                # side has cousin evidence; no artificial RP at every cut.
                for left,right in zip(nodes,nodes[1:]):
                    a,ga=choice_at(left,i); b,gb=choice_at(right,i)
                    if a is None or b is None or a==b:
                        continue
                    if not any(m.sibling==name and m.colors.intersection(choices[i])
                               and not any(set(colors)<=m.colors for colors in side_colors)
                               for j in (left,right) for m in active_matches[j]) and not any(
                        m.side==side and name in m.pair and m.start<=atoms[j].start and atoms[j].end<=m.end
                        for j in (left,right) for m in relative_evidence.get(col,())):
                        continue
                    result.add('WARNING','REFINE_COUSIN_RP_CANDIDATE',ws.title,ws.cell(layout.rp_row,col).coordinate,
                        '{} {}: different preferred grandparents in {}–{} and {}–{} bp (minimum score margin {:.3f}); '
                        'review possible hidden RP near interval boundary, not a located crossover. {}No RP inserted.'.format(
                            name,side,atoms[left].start,atoms[left].end,atoms[right].start,atoms[right].end,min(ga,gb),
                            'High-confidence assignment retained; ' if confidence=='high' and clean(cell.value) else ''))
                if len(selected)!=1 or None in selected:
                    if color is None and not clean(cell.value):
                        result.add('INFO','REFINE_AMBIGUOUS',ws.title,cell.coordinate,'{} {}: no unique whole-core grandparent choice across inference intervals and sensitivity policy; left blank.'.format(name,side))
                    elif len(selected-{None})>1:
                        result.add('WARNING','REFINE_INTERVAL_REVIEW',ws.title,cell.coordinate,
                            '{} {}: interval model favors differing grandparents within one workbook cell; existing assignment retained.'.format(name,side))
                    continue
                best=next(iter(selected))
                assert best is not None
                gap=min(g for _,g in decisions)
                proposed=choices[i][best]
                label=palette.originals[palette.labels[proposed]]
                if color is not None and color!=proposed and clean(cell.value):
                    code='REFINE_HIGH_REVIEW' if confidence=='high' else 'REFINE_ASSIGNMENT_REVIEW'
                    result.add('WARNING',code,ws.title,cell.coordinate,
                        '{} {}: current {!r}; competing model favors {!r} (minimum score margin {:.3f}). Existing cell retained.'.format(name,side,clean(cell.value),label,gap))
                    continue
                if clean(cell.value) or cell.coordinate!=ws.cell(row,col).coordinate or cell.comment or cell.data_type=='f':
                    continue
                if view.color(row,col) not in (None,proposed,("FF00FF" if side=="maternal" else "98FF00")):
                    continue
                if any(cell.coordinate in merged for merged in view.ranges):
                    continue
                if (not allow_fills or tables.problems or proposed not in donors or any(
                    conflicts[j] or name not in local_data[j] or independent[j][bits[:,i]==best].min()>1e-8
                    for j in nodes)):
                    continue
                fills.append(Fill(ws.title,cell.coordinate,label,proposed,donors[proposed],gap))
                result.add('INFO','REFINE_FILL',ws.title,cell.coordinate,
                    '{} {}: permitted provisional blank fill {!r}; written only when a new copy is requested (minimum score margin {:.3f}).'.format(name,side,label,gap))
        # If a fully assigned core has a cluster of incompatible raw calls,
        # compare every one-track switch and returning two-switch excursion
        # against the BEST constant genotype fit, not just the current phase.
        # This is targeted discovery, not an unrestricted all-marker decoder.
        for col in run:
            nodes=block_nodes[col]
            rows=[m for j in nodes for m in raw_local[j]]
            state=tuple(x[0] for x in evidence[nodes[0]])
            if len(rows)<10 or None in state:
                continue
            pattern=state_pattern(state)
            current=sum(snp_genotype_cost(pattern,m.calls) for m in rows)
            if current<3:
                continue
            from collections import Counter
            counts=Counter(m.calls for m in rows)
            constant=min(sum(snp_genotype_cost(p,c)*k for c,k in counts.items()) for p in set(signatures))
            if constant<3:
                continue
            candidates=[]
            for i,(name,side,row) in enumerate(layout.tracks):
                other=list(state); other[i]=choices[i][1-choices[i].index(state[i])]
                other=tuple(other)
                for path in ([state,other],[state,other,state]):
                    k=len(path)-1
                    fit=fit_snp_path(path,rows)
                    cut=[0]+fit.cuts+[len(rows)]
                    if constant-fit.cost<3*k or any(b-a<3 for a,b in zip(cut,cut[1:])):
                        continue
                    candidates.append((fit.cost+2.5*k, name,side,fit,k))
            if candidates:
                minimum=min(v[0] for v in candidates)
                for _,name,side,fit,k in [v for v in candidates if abs(v[0]-minimum)<1e-8]:
                    ranges=[]
                    for lo,hi in fit.cut_ranges:
                        ranges.append((rows[lo-1].position if lo else coremap[col].start,
                                       rows[hi].position if hi<len(rows) else coremap[col].end))
                    result.add('WARNING','REFINE_RAW_RP_CANDIDATE',ws.title,ws.cell(layout.rp_row,col).coordinate,
                        '{} {}: {} candidate switch(es) inside core, raw brackets {}; best constant {} vs {} incompatible calls. Review map and cousin evidence; no RP inserted.'.format(name,side,k,ranges,constant,fit.cost))
        for left,right in zip(run,run[1:]):
            j=block_nodes[left][-1]
            possible=np.argwhere(np.isclose(fwd[j][:,None]+edges[j]+full[j+1]+bwd[j+1],score,atol=1e-8,rtol=0))
            patterns={tuple(layout.names[i] for i,x in enumerate(changed_sibling[a,b]) if x) for a,b in possible}
            mark=ws.cell(layout.rp_row,left)
            expected,problem=parse_rp(mark.value,layout.names)
            if len(patterns)>1:
                result.add('INFO','REFINE_RP_ALTERNATIVES',ws.title,mark.coordinate,
                    'Equally scoring switch sets: {}. No RP changed.'.format(sorted(patterns)))
            elif patterns:
                observed=set(next(iter(patterns)))
                if not problem and observed!=expected:
                    result.add('WARNING','REFINE_RP_REVIEW',ws.title,mark.coordinate,
                        'Workbook RP={!r}; model switch set {}. Review existing boundary; no RP changed.'.format(clean(mark.value),sorted(observed)))
    return fills

# ---------------------------------------------------------------------------
# Local, review-only correction hypotheses on a common candidate grid.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class HypothesisMetrics:
    """Unweighted observations plus the separately attributable score terms."""
    raw_calls: int
    fir_conflicts: int
    match_conflicts: int
    weak_hir_conflicts: int
    no_match_conflicts: int
    absolute_conflicts: int
    relative_conflicts: int
    table_cost: float
    absence_cost: float
    raw_cost: float
    absolute_cost: float
    relative_cost: float
    assignment_cost: float
    transition_cost: float
    rp_label_cost: float
    cost: float
    sensitivity_cost: float


@dataclass(frozen=True)
class CorrectionHypothesis:
    family: str
    states: tuple                  # one state index per interval
    metrics: HypothesisMetrics
    tied_paths: int
    alternatives: tuple            # bounded sample of other optimal paths
    changes: tuple                 # interval-specific, human-readable cell edits
    switches: tuple                # candidate bracket and affected tracks
    boundary_reviews: tuple        # review-only changes at existing edges
    high_confidence: bool


@dataclass(frozen=True)
class CorrectionReview:
    sheet: str
    column: str
    start: int
    end: int
    intervals: tuple               # inclusive (start, end) per grid interval
    tracks: tuple                  # (sibling, side, cell address)
    labels: tuple                  # two possible GP labels per track
    current: tuple                 # bit values, -1 = unassigned
    reasons: tuple
    marker_count: int
    informative_evidence: bool
    pair_evidence: tuple          # interval, pair, MATCH/FIR coverage or None
    hypotheses: tuple
    sensitivity_baseline: float
    sensitivity_best: tuple        # best cost per family on same grid
    coordinate_review: bool
    anonymous: bool
    omitted_cuts: int
    left_context: str
    right_context: str


def _correction_bits(n):
    """Index states by the binary code of their tracks (no dense S x S matrix)."""
    ids=np.arange(1 << (2*n), dtype=np.int32)
    return ((ids[:,None] >> np.arange(2*n)) & 1).astype(np.int8)


def _count_dp_paths(emissions, allowed, left, right, edge_weights):
    """Exact 0/1/2 *internal track changes* on a finite, common grid.

    One track can switch twice, or two tracks can each switch once. Two flips
    at the same boundary are allowed but are not evidence of separated RPs.
    No unrestricted quadratic transition matrix or arbitrary beam is used.
    Returns per-family optimum and bounded examples of equally scoring paths.
    """
    nstates=len(emissions[0])
    track_count=nstates.bit_length()-1
    ids=np.arange(nstates,dtype=np.int32)
    masks: List[Tuple[int, int, Tuple[int, ...]]] = [(0,0,())]
    masks.extend((1,1<<i,(i,)) for i in range(track_count))
    masks.extend((2,(1<<i)|(1<<j),(i,j)) for i,j in combinations(range(track_count),2))
    steps=[(k,mask,tracks,ids^mask) for k,mask,tracks in masks]
    dp=np.full((3,nstates),np.inf)
    dp[0]=emissions[0]+left
    dp[0,~allowed]=np.inf
    counts=np.zeros((3,nstates),dtype=np.int64)
    counts[0,np.isfinite(dp[0])]=1
    layers=[dp.copy()]
    # Saturate safely; ties are qualitative, not posterior probabilities.
    limit=10**9
    for emission,weights in zip(emissions[1:],edge_weights):
        new=np.full_like(dp,np.inf)
        nc=np.zeros_like(counts)
        for k,mask,tracks,src in steps:
            penalty=sum(weights[i%2] for i in tracks)
            for c in range(k,3):
                values=dp[c-k,src]+penalty+emission
                best=new[c]
                better=values<best-1e-9
                equal=np.isfinite(values)&np.isclose(values,best,atol=1e-9,rtol=0)
                nc[c]=np.where(better,counts[c-k,src],np.where(equal,np.minimum(limit,nc[c]+counts[c-k,src]),nc[c]))
                new[c]=np.minimum(best,values)
        new[:,~allowed]=np.inf
        nc[:,~allowed]=0
        dp,counts=new,nc
        layers.append(dp.copy())

    def examples(c, final_score, final_ids, maximum=3):
        out=[]
        # Traverse backwards through all optimal predecessors, retaining
        # representative complete paths without combinatorial materialization.
        stack=[(len(layers)-1,c,int(state),(int(state),)) for state in reversed(final_ids[:maximum])]
        while stack and len(out)<maximum:
            j,k,state,path=stack.pop()
            if j==0:
                out.append(tuple(reversed(path)))
                continue
            weights=edge_weights[j-1]
            options=[]
            for cost,mask,tracks,_ in steps:
                if cost>k:
                    continue
                prev=state^mask
                value=layers[j-1][k-cost,prev]+sum(weights[i%2] for i in tracks)+emissions[j][state]
                if np.isfinite(value) and abs(value-layers[j][k,state])<=1e-8:
                    options.append((j-1,k-cost,prev,path+(prev,)))
            stack.extend(reversed(options))
        return tuple(out)

    result={}
    for c in (1,2):
        scores=dp[c]+right
        best=float(scores.min())
        if not np.isfinite(best):
            continue
        finalists=np.flatnonzero(np.isclose(scores,best,atol=1e-8,rtol=0))
        count=min(limit,int(counts[c,finalists].sum()))
        paths=examples(c,best,finalists)
        if paths:
            result[c]=(best,count,paths)
    return result


class CorrectionHypothesisEvaluator:
    """Bounded local search against primary VP numeric tables and named states.

    All families use exactly the same atoms, scoring policy and fixed
    immediately adjacent *fully assigned* mapped cores. Unknown neighbors
    provide no label constraint; ignored/unmapped boundaries are not crossed.
    This is a local review tool, not a second genome scanner or a new global
    phasing pipeline. Its proposals do not authorize workbook writes.
    """
    MAX_SIBLINGS=6
    MAX_INTERNAL_CUTS=32

    def __init__(self, view, layout, palette, cores, tables, markers: "List[SNPMarker]", states,
                 result, prior, *, coordinate_review=False, anonymous=False,
                 cousin_evidence=None, relative_evidence=None):
        try:
            from .visual_phasing_checker import (SIDES, clean, gp_name, IGNORE, parse_rp,
                merge_bp_intervals, snp_genotype_cost, state_pattern, fit_snp_path)
        except ImportError:
            from visual_phasing_checker import (SIDES, clean, gp_name, IGNORE, parse_rp,
                merge_bp_intervals, snp_genotype_cost, state_pattern, fit_snp_path)
        self.view,self.ws,self.layout,self.palette=view,view.ws,layout,palette
        self.cores={c.column:c for c in cores}
        self.tables,self.markers,self.states=tables,sorted(markers,key=lambda m:m.position),states
        self.result,self.prior=result,prior
        self.coordinate_review,self.anonymous=coordinate_review,anonymous
        self.cousin_evidence=cousin_evidence or {}
        self.relative_evidence=relative_evidence or {}
        self.clean,self.gp_name,self.ignore,self.parse_rp=clean,gp_name,IGNORE,parse_rp
        self.genotype_cost,self.pattern,self.fit=snp_genotype_cost,state_pattern,fit_snp_path
        self.sides=SIDES
        self.choices=[tuple(sorted(palette.sides[side])) for _,side,_ in layout.tracks]
        self.labels=tuple(tuple(palette.originals[palette.labels[c]] for c in choices) for choices in self.choices)
        self.bits=_correction_bits(len(layout.names))
        self.ids=np.arange(len(self.bits),dtype=np.int32)
        self.patterns=[self.pattern(tuple(self.choices[i][k] for i,k in enumerate(row))) for row in self.bits]
        self.pair_values={(layout.names[a],layout.names[b]):
                          (self.bits[:,2*a]==self.bits[:,2*b]).astype(np.int8)+(self.bits[:,2*a+1]==self.bits[:,2*b+1])
                          for a,b in combinations(range(len(layout.names)),2)}
        self.by_kind={}
        for seg in tables.segments:
            self.by_kind.setdefault((seg.pair,seg.kind),[]).append((seg.start,seg.end))
        self.by_kind={key:merge_bp_intervals(vals) for key,vals in self.by_kind.items()}
        self.maps=prior.load()
        self.positions=[m.position for m in self.markers]

    def current(self,col):
        values=[]
        for i,(name,side,row) in enumerate(self.layout.tracks):
            c=self.states.get((name,side,col))
            text=self.gp_name(self.view.cell(row,col).value)
            if c not in self.choices[i] or text not in ('',self.palette.labels[c]):
                values.append(-1)
            else:
                values.append(self.choices[i].index(c))
        return tuple(values)

    def _markers(self,a,b):
        from bisect import bisect_left,bisect_right
        return self.markers[bisect_left(self.positions,a):bisect_right(self.positions,b)]

    def candidate_grid(self,core,current,rows):
        """Observed segment endpoints, raw conflict clusters and raw-fit cuts.

        Raw fits only propose positions; every hypothesis is then scored
        on the same grid. No endpoint is presumed an RP. If capped, report
        the number omitted rather than claiming exhaustive localization.
        """
        cuts={}
        def add(p,priority):
            if core.start<p<=core.end:
                cuts[p]=max(priority,cuts.get(p,0))
        for ranges in self.by_kind.values():
            for a,b in ranges:
                add(a,2); add(b+1,2)
        for m in (*self.cousin_evidence.get(core.column,()),*self.relative_evidence.get(core.column,())):
            # All-four/no-information absolute evidence adds no cuts.
            if hasattr(m,'colors') and any(set(colors)<=m.colors for colors in self.choices[:2]):
                continue
            add(m.start,2); add(m.end+1,2)
        if -1 not in current and rows:
            state=tuple(self.choices[i][k] for i,k in enumerate(current))
            pattern=self.pattern(state)
            bad=[m.position for m in rows if self.genotype_cost(pattern,m.calls)>0]
            clusters=[]
            for pos in bad:
                if not clusters or pos-clusters[-1][-1]>100000:
                    clusters.append([])
                clusters[-1].append(pos)
            for group in clusters:
                if len(group)>=3:
                    add(group[0],3); add(group[-1]+1,3)
            # Detect a change even when the workbook RP grid has no cousin
            # endpoints. Test both directions and returning excursions.
            if len(bad)>=3 and len(rows)>=10:
                original=sum(self.genotype_cost(pattern,m.calls) for m in rows)
                for i in range(len(current)):
                    other=list(state); other[i]=self.choices[i][1-current[i]]
                    for path in ([state,tuple(other)],[tuple(other),state],[state,tuple(other),state]):
                        fit=self.fit(path,rows)
                        edges=[0]+fit.cuts+[len(rows)]
                        if original-fit.cost>=3*(len(path)-1) and all(b-a>=3 for a,b in zip(edges,edges[1:])):
                            for index in fit.cuts:
                                if 0<index<len(rows):
                                    add((rows[index-1].position+rows[index].position+1)//2,4)
        selected=sorted(cuts,key=lambda p:(-cuts[p],p))[:self.MAX_INTERNAL_CUTS]
        limits=sorted({core.start,core.end+1,*selected})
        return tuple((a,b-1) for a,b in zip(limits,limits[1:])),len(cuts)-len(selected)

    def _fraction(self,pair,kind,a,b):
        return sum(max(0,min(b,y)-max(a,x)+1) for x,y in self.by_kind.get((pair,kind),()))/(b-a+1)

    def _weights(self,chrom,a,b):
        if self.prior.mode=='fixed' or a>=b:
            return (1.,1.)
        weights=[]
        for series in self.prior.series:
            bp,cm=self.maps[series][chrom]
            if a<bp[0] or b>bp[-1]:
                return (1.,1.)
            d=float(np.interp(b,bp,cm)-np.interp(a,bp,cm))
            weights.append(relative_switch_cost(d,self.prior)[0])
        return tuple(weights)

    def _neighbor(self,core,direction):
        """Cost against fixed neighboring column, independent of candidate state."""
        ncol=core.column+direction
        neighbor=self.cores.get(ncol)
        empty=(np.zeros(len(self.bits)),)*3
        label='no mapped adjacent core'
        if neighbor is None:
            return empty,None,label
        left=neighbor if direction<0 else core
        right=core if direction<0 else neighbor
        mark=self.ws.cell(self.layout.rp_row,left.column)
        if self.ignore.fullmatch(self.clean(mark.value)) or self.ignore.fullmatch(self.clean(self.ws.cell(self.layout.rp_row+1,left.column).value)):
            return empty,None,'ignored boundary'
        other=self.current(ncol)
        if -1 in other:
            return empty,None,'adjacent assignment incomplete; not fixed'
        expected,problem=self.parse_rp(mark.value,self.layout.names)
        changes=self.bits!=np.asarray(other)
        nm=changes[:,::2].sum(axis=1)
        npat=changes[:,1::2].sum(axis=1)
        weights=self._weights(core.chromosome,left.end,right.start)
        cost=weights[0]*nm+weights[1]*npat
        fixed=nm+npat
        flags=np.array([n in expected for n in self.layout.names])
        rp=.25*np.count_nonzero((changes[:,::2]|changes[:,1::2])!=flags,axis=1) if expected and not problem else np.zeros(len(self.bits))
        details=(mark.coordinate,other,expected if not problem else None,left.end,right.start)
        return (cost,rp,fixed),details,'{}; fixed assignments, gap {:,}–{:,} bp'.format(
            self.ws.cell(self.layout.rp_row,ncol).column_letter,left.end,right.start)

    def _emissions(self,core,current,intervals):
        """Separate score terms and observable mismatch counts for explanation."""
        from collections import Counter
        S=len(self.bits)
        confidences=[font_confidence(self.view.cell(row,core.column),self.view.theme)=='high'
                     and bool(self.gp_name(self.view.cell(row,core.column).value)) for _,_,row in self.layout.tracks]
        changed=(self.bits!=np.asarray(current))&(np.asarray(current)>=0)
        full_anchor=changed@np.asarray([8. if c else 2. for c in confidences])
        weak_anchor=changed@np.asarray([8. if c else .5 for c in confidences])
        components=[]
        observations=[]
        for a,b in intervals:
            size=(b-a+1)/750000.
            f=(b-a+1)/(core.end-core.start+1)
            table,absence,absolute,relative=(np.zeros(S) for _ in range(4))
            counts=np.zeros((7,S),dtype=np.int32)
            for pair,sharing in self.pair_values.items():
                fir=self._fraction(pair,'FIR',a,b); match=self._fraction(pair,'MATCH',a,b)
                if fir>=.85:
                    counts[1]+=sharing!=2
                    table+=4.*size*(sharing!=2)
                elif match>=.85:
                    counts[2]+=sharing==0
                    table+=.5*size*(sharing==0)
                    if (pair,'FIR') in self.tables.present and fir<=.15:
                        counts[3]+=sharing==2
                        table+=.5*size*(sharing==2)
                elif (pair,'MATCH') in self.tables.present and max(fir,match)<=.15:
                    counts[4]+=sharing!=0
                    absence+=.05*size*(sharing!=0)
            seen=set()
            for m in self.cousin_evidence.get(core.column,()):
                if m.start<=a and b<=m.end and (m.sibling,m.colors) not in seen:
                    seen.add((m.sibling,m.colors))
                    idx=self.layout.names.index(m.sibling)*2
                    compatible=np.array([self.choices[idx][x] in m.colors or self.choices[idx+1][y] in m.colors
                                         for x,y in self.bits[:,idx:idx+2]])
                    counts[5]+=~compatible
                    absolute+=4.*f*(~compatible)
            seen=set()
            for m in self.relative_evidence.get(core.column,()):
                if m.start<=a and b<=m.end and (m.pair,m.side) not in seen:
                    seen.add((m.pair,m.side))
                    i,j=(self.layout.names.index(n)*2+self.sides.index(m.side) for n in m.pair)
                    violated=self.bits[:,i]!=self.bits[:,j]
                    counts[6]+=violated
                    relative+=2.*f*violated
            calls=Counter(m.calls for m in self._markers(a,b))
            if calls:
                scores={p:sum(self.genotype_cost(p,c)*n for c,n in calls.items()) for p in set(self.patterns)}
                counts[0]=[scores[p] for p in self.patterns]
            raw=.4*counts[0]
            components.append((table,absence,raw,absolute,relative,full_anchor*f,weak_anchor*f))
            observations.append(counts)
        return components,observations,changed.sum(axis=1),confidences

    def evaluate(self,core,reasons, *, lock_anchors=False):
        current=self.current(core.column)
        rows=self._markers(core.start,core.end)
        intervals,omitted=self.candidate_grid(core,current,rows)
        components,observations,changes,confidence=self._emissions(core,current,intervals)
        allowed=np.ones(len(self.bits),dtype=bool)
        if lock_anchors:
            if any(c and k < 0 for c,k in zip(confidence,current)):
                raise ValueError('Black-font assignment is not a recognized named state')
            allowed=np.all((self.bits==np.asarray(current)) | ~np.asarray(confidence),axis=1)
        left,ldetails,ltext=self._neighbor(core,-1)
        right,rdetails,rtext=self._neighbor(core,1)
        weights=[self._weights(core.chromosome,(a+b)//2,(c+d)//2)
                 for (a,b),(c,d) in zip(intervals,intervals[1:])]
        full=[sum(c[:6]) for c in components]
        weak=[c[0]+c[2]+c[3]+.5*c[4]+c[6] for c in components]
        left_full,right_full=left[0]+left[1],right[0]+right[1]
        # H0 is the best completion of the unchanged workbook, NOT an
        # arbitrarily completed assignment when there are blank cells.
        constant=sum(full)+left_full+right_full
        constant_weak=sum(weak)+left[2]+right[2]
        families={}
        sensitivity={}
        for label,mask in [('H0 Retain / complete',changes==0),('H1 Change one assignment',changes==1),
                           ('H2 Change multiple assignments',changes>=2)]:
            mask=mask & allowed
            if not mask.any():
                continue
            score=float(constant[mask].min())
            finalists=np.flatnonzero(mask&np.isclose(constant,score,atol=1e-8,rtol=0))
            paths=tuple((int(s),)*len(intervals) for s in finalists[:3])
            families[label]=(score,len(finalists),paths)
            sensitivity[label]=float(constant_weak[mask].min())
        if len(intervals)>1:
            full_dp=_count_dp_paths(full,allowed,left_full,right_full,weights)
            weak_dp=_count_dp_paths(weak,allowed,left[2],right[2],[(1.,1.)]*len(weights))
            for k,label in [(1,'H6 One internal track switch'),(2,'H7 Two internal track switches')]:
                if k in full_dp:
                    families[label]=full_dp[k]
                    sensitivity[label]=weak_dp[k][0]

        tracks=tuple((n,s,self.ws.cell(r,core.column).coordinate) for n,s,r in self.layout.tracks)
        def describe(path):
            obs=np.sum([o[:,s] for o,s in zip(observations,path)],axis=0)
            terms=np.sum([[v[s] for v in c] for c,s in zip(components,path)],axis=0)
            switch_cost=0.; fixed=0
            switches=[]
            from bisect import bisect_left
            for j,(u,v) in enumerate(zip(path,path[1:])):
                flip=np.flatnonzero(self.bits[u]!=self.bits[v])
                if not len(flip):
                    continue
                switch_cost+=sum(weights[j][i%2] for i in flip)
                fixed+=len(flip)
                cut=intervals[j+1][0]
                p=bisect_left(self.positions,cut)
                # These bound the proposed grid cut, not an exhaustive
                # confidence interval or a claimed crossover position.
                lo=max(core.start,self.positions[p-1]) if p else core.start
                hi=min(core.end,self.positions[p]) if p<len(self.positions) else core.end
                switches.append((cut,min(lo,cut),max(hi,cut),tuple('{} {}'.format(*tracks[i][:2]) for i in flip)))
            tc=float(left[0][path[0]]+right[0][path[-1]]+switch_cost)
            rc=float(left[1][path[0]]+right[1][path[-1]])
            sc=float(terms[0]+terms[2]+terms[3]+.5*terms[4]+terms[6]+left[2][path[0]]+right[2][path[-1]]+fixed)
            metrics=HypothesisMetrics(
                raw_calls=int(obs[0]), fir_conflicts=int(obs[1]), match_conflicts=int(obs[2]),
                weak_hir_conflicts=int(obs[3]), no_match_conflicts=int(obs[4]),
                absolute_conflicts=int(obs[5]), relative_conflicts=int(obs[6]),
                table_cost=float(terms[0]), absence_cost=float(terms[1]), raw_cost=float(terms[2]),
                absolute_cost=float(terms[3]), relative_cost=float(terms[4]), assignment_cost=float(terms[5]),
                transition_cost=tc, rp_label_cost=rc, cost=float(sum(terms[:6])+tc+rc), sensitivity_cost=sc)
            edits=[]
            high=False
            for (a,b),s in zip(intervals,path):
                for i,k in enumerate(self.bits[s]):
                    if current[i]!=k:
                        high=high or (current[i]>=0 and confidence[i])
                        edits.append((tracks[i][2],a,b,'unassigned' if current[i]<0 else self.labels[i][current[i]],self.labels[i][k]))
            # Merge identical neighboring edits for easier instructions.
            merged=[]
            for address,a,b,old,new in sorted(edits,key=lambda e:(e[0],e[3],e[4],e[1])):
                if merged and (address,old,new)==(merged[-1][0],merged[-1][3],merged[-1][4]) and a==merged[-1][2]+1:
                    prev=merged.pop(); merged.append((address,prev[1],b,old,new))
                else:
                    merged.append((address,a,b,old,new))
            boundary=[]
            inside={name for _,_,_,names in switches for name in names}
            for d,s in [(ldetails,path[0]),(rdetails,path[-1])]:
                if d is None:
                    continue
                address,other,expected,a,b=d
                if expected is None:
                    continue
                flip=np.flatnonzero(self.bits[s]!=np.asarray(other))
                names={tracks[i][0] for i in flip}
                if names!=expected:
                    removed=expected-names
                    moved=any(t.rsplit(' ',1)[0] in removed for t in inside)
                    action='H4 possible relocation' if moved else ('H3 review removal' if not names and expected else 'H5 review attribution')
                    boundary.append((address,action,', '.join(sorted(expected)) or '(none)',', '.join(sorted(names)) or '(none)',a,b))
            return metrics,tuple(merged),tuple(switches),tuple(boundary),high

        hypotheses=[]
        for family,(score,ties,paths) in families.items():
            path=paths[0]
            metrics,edits,switches,boundary,high=describe(path)
            assert abs(metrics.cost-score)<1e-6, (metrics.cost,score)
            hypotheses.append(CorrectionHypothesis(family,path,metrics,ties,paths[1:],edits,switches,boundary,high))
        hypotheses.sort(key=lambda h:(h.metrics.cost,h.metrics.sensitivity_cost,h.family))
        return CorrectionReview(self.ws.title,self.ws.cell(self.layout.rp_row,core.column).column_letter,core.start,core.end,
                                intervals,tracks,self.labels,current,tuple(sorted(reasons)),len(rows),
                                any(np.ptp(c[0])+np.ptp(c[2])+np.ptp(c[3])+np.ptp(c[4]) > 0 for c in components),
                                tuple((j,pair,self._fraction(pair,'MATCH',a,b) if (pair,'MATCH') in self.tables.present else None,
                                       self._fraction(pair,'FIR',a,b) if (pair,'FIR') in self.tables.present else None)
                                      for j,(a,b) in enumerate(intervals) for pair in self.pair_values
                                      if (pair,'MATCH') in self.tables.present or (pair,'FIR') in self.tables.present),
                                tuple(hypotheses),
                                sensitivity['H0 Retain / complete'],tuple(sorted(sensitivity.items())),
                                self.coordinate_review,self.anonymous,omitted,ltext,rtext)


def evaluate_correction_hypotheses(view,layout,palette,cores,tables,markers,states,result,prior,
                                   *,coordinate_review=False,cousin_evidence=None,relative_evidence=None):
    """Public review-only API. Appends structured CorrectionReview objects.

    Targets conflicting/incomplete mapped columns, not every already
    consistent cell. No cousins, raw files or grandparent names are required.
    """
    import re
    try:
        from .visual_phasing_checker import Palette
    except ImportError:
        from visual_phasing_checker import Palette
    if not cores:
        return []
    if not 2<=len(layout.names)<=CorrectionHypothesisEvaluator.MAX_SIBLINGS:
        result.notes.append('  {} correction search: exact local search is limited to 2–6 siblings; ordinary checks retained.'.format(view.ws.title))
        return []
    if tables.problems:
        result.notes.append('  {} correction search skipped: malformed numeric tables; repair input first.'.format(view.ws.title))
        return []
    anonymous=palette is None
    if anonymous:
        # Labels are arbitrary whole-side complements, NOT named assignments.
        labels={'M0':'maternal A','M1':'maternal B','P0':'paternal A','P1':'paternal B'}
        palette=Palette({'maternal':{'M0','M1'},'paternal':{'P0','P1'}},labels,{v:v for v in labels.values()})
        states={}
    relevant={'PAIRWISE_IBD_MISMATCH','PAIRWISE_TABLE_MISMATCH','MIXED_PAIRWISE_BLOCK',
              'SNP_CONFLICT_CLUSTER','SNP_PARTIAL_CONFLICT','SNP_SPLIT_RP',
              'REFINE_ASSIGNMENT_REVIEW','REFINE_HIGH_REVIEW','REFINE_RP_REVIEW',
              'REFINE_RAW_RP_CANDIDATE','REFINE_COUSIN_RP_CANDIDATE','REFINE_INTERVAL_REVIEW',
              'COUSIN_ASSIGNMENT_MISMATCH','COUSIN_RELATIVE_MISMATCH',
              'RP_WRONG_SIBLING','UNMARKED_SWITCH','MULTIPLE_SWITCHES','MULTIPLE_RP_NAMES',
              'RP_WITHOUT_SWITCH','SNP_INCOMPATIBLE','INVALID_RP'}
    reasons={}
    from openpyxl.utils import column_index_from_string
    for issue in result.issues:
        if issue.sheet!=view.ws.title or issue.code not in relevant:
            continue
        for letters in re.findall(r'(?<![A-Z])[A-Z]{1,3}(?=\d|:|->|$)',issue.location):
            col=column_index_from_string(letters)
            reasons.setdefault(col,set()).add(issue.code)
            if issue.code in ('REFINE_RP_REVIEW','SNP_SPLIT_RP','RP_WRONG_SIBLING','UNMARKED_SWITCH','RP_WITHOUT_SWITCH','MULTIPLE_SWITCHES'):
                reasons.setdefault(col+1,set()).add(issue.code)
    for core in cores:
        if anonymous or any(states.get((name,side,core.column)) is None for name,side,_ in layout.tracks):
            reasons.setdefault(core.column,set()).add('unassigned or incomplete phase')
    if not reasons:
        return []
    evaluator=CorrectionHypothesisEvaluator(view,layout,palette,cores,tables,markers,states,result,prior,
                                             coordinate_review=coordinate_review,anonymous=anonymous,
                                             cousin_evidence=cousin_evidence,relative_evidence=relative_evidence)
    reviews=[evaluator.evaluate(c,reasons[c.column]) for c in cores if c.column in reasons]
    result.correction_reviews.extend(reviews)
    return reviews


def _review_status(review):
    """Review priority, not a calibrated probability or write permission."""
    base=next(h for h in review.hypotheses if h.family.startswith('H0 '))
    best=review.hypotheses[0]
    gain=base.metrics.cost-best.metrics.cost
    # A useful proposal must improve observed evidence, not merely lower
    # the prior or resolve an arbitrary color permutation.
    bm,hm=base.metrics,best.metrics
    improved=(hm.raw_cost+hm.table_cost+hm.absolute_cost+hm.relative_cost <
              bm.raw_cost+bm.table_cost+bm.absolute_cost+bm.relative_cost-1e-8)
    weak_opt=min(v for _,v in review.sensitivity_best)
    tied=sum(h.tied_paths for h in review.hypotheses if abs(h.metrics.cost-hm.cost)<1e-8)
    if not review.informative_evidence:
        status='Insufficient informative evidence'
    elif gain<.25:
        status='Retain / ambiguous'
    elif not improved:
        status='Prior-driven; inspect only'
    elif hm.sensitivity_cost>weak_opt+.25 or review.sensitivity_baseline-hm.sensitivity_cost<.25:
        status='Sensitive to scoring policy'
    elif tied>1:
        status='Competing equally scored paths'
    elif review.coordinate_review or review.omitted_cuts:
        status='Verify map / search coverage'
    elif best.high_confidence:
        status='Review high-confidence anchor'
    else:
        status='Candidate to test'
    return status,gain,base,best


def _chromosome_order(sheet):
    """Natural autosome ordering for display, preserving non-autosome labels."""
    import re
    match=re.fullmatch(r'chr(?:omosome)?\s*(\d+)',str(sheet),re.I)
    return (int(match.group(1)),str(sheet)) if match else (999,str(sheet))


def _direct_evidence(metrics):
    """Separate conflict counts; not a single combined likelihood."""
    return (metrics.raw_calls, metrics.fir_conflicts, metrics.match_conflicts,
            metrics.absolute_conflicts, metrics.relative_conflicts)


def _action_rows(reviews):
    """Prioritize observed discrepancies; keep map/anchor cautions independent.

    This changes presentation, not inference or fill eligibility. A review
    priority is not a statistical confidence level. Thresholds are descriptive
    triage heuristics, deliberately visible in the Markdown report.
    """
    major, other, unresolved=[],[],[]
    for r in reviews:
        status,gain,base,best=_review_status(r)
        before,after=_direct_evidence(base.metrics),_direct_evidence(best.metrics)
        delta=tuple(a-b for a,b in zip(before,after))
        # Larger, distributed raw improvements should not disappear merely
        # because mapping is provisional. A positive-table-only correction
        # is also useful when it does not introduce other positive conflicts.
        strong_raw=delta[0]>=10 and 2*delta[0]>=before[0]
        strong_tables=(delta[1]>0 or delta[2]>0) and min(delta)>=0
        meaningful=(status not in ('Insufficient informative evidence','Prior-driven; inspect only')
                    and r.informative_evidence and gain>=.25
                    and any(x>0 for x in delta))
        alternative=None
        # Compare existing family champions, not a new search. Highlight
        # both competing explanations and a lower-scoring path that improves
        # at least one direct observation ignored by the preferred solution.
        if meaningful:
            alternatives=[h for h in r.hypotheses if h is not best and not h.family.startswith('H0 ')
                          and any(x<y for x,y in zip(_direct_evidence(h.metrics),before))]
            better=[h for h in alternatives
                    if any(x<y for x,y in zip(_direct_evidence(h.metrics),after))]
            close=[h for h in alternatives if h.metrics.cost-best.metrics.cost<=.25+1e-8]
            alternative=next(iter(better or close),None)
            row=(r,status,gain,base,best,delta,alternative)
            (major if strong_raw or strong_tables else other).append(row)
        elif (before[0]>=3 or any(before[1:]) or 'SNP_CONFLICT_CLUSTER' in r.reasons or
              base.boundary_reviews or status=='Prior-driven; inspect only'):
            unresolved.append((r,status,gain,base,best,delta,None))
    # Absolute raw gain first, then reduction in raw call burden per locus.
    # Conflicts are displayed separately; we do not sum raw and table counts.
    def order(row):
        r,status,gain,base,best,delta,_=row
        return (-delta[0],-delta[0]/max(1,r.marker_count),-delta[1],-delta[2],
                -delta[3],-delta[4],-gain,_chromosome_order(r.sheet),r.start)
    major.sort(key=order)
    other.sort(key=order)
    unresolved.sort(key=lambda row:(-row[3].metrics.raw_calls,
                      -row[3].metrics.fir_conflicts,-row[3].metrics.match_conflicts,
                      -row[3].metrics.absolute_conflicts,-row[3].metrics.relative_conflicts,
                      _chromosome_order(row[0].sheet),row[0].start))
    return major,other,unresolved


def _format_action_summary(reviews,t):
    """Concise, human-actionable first section; no changes to the workbook."""
    major,other,unresolved=_action_rows(reviews)

    def location(r):
        return '{} {} ({:.3f}–{:.3f} Mb)'.format(r.sheet,r.column,r.start/1e6,r.end/1e6)

    def changes(r,h):
        names={address:'{} {}'.format(name,side) for name,side,address in r.tracks}
        edits=[]
        for address,a,b,old,new in h.changes:
            edits.append('{} ({}): {} → {}{}'.format(address,names.get(address,'track'),old,new,
                '' if (a,b)==(r.start,r.end) else ' [{:.6f}–{:.6f} Mb]'.format(a/1e6,b/1e6)))
        switches=['RP near {:,} bp ({})'.format(cut,', '.join(tracks))
                  for cut,lo,hi,tracks in h.switches]
        boundary=['{}: {} ({} → {})'.format(addr,action[3:] if action.startswith(('H3 ','H4 ','H5 ')) else action,old,new)
                  for addr,action,old,new,a,b in h.boundary_reviews]
        # Always show every proposed RP, even for complex or tied paths. The
        # full assignment path below is authoritative for truncated edits.
        selected=edits[:4]
        if len(edits)>4:
            selected.append('+{} edits (see details)'.format(len(edits)-4))
        return '; '.join(selected+switches+boundary) or 'No specific assignment/RP change'

    def evidence(r,base,best):
        bm,hm=base.metrics,best.metrics
        raw='raw {} → {} / {:,} loci'.format(bm.raw_calls,hm.raw_calls,r.marker_count) if r.marker_count else 'raw not supplied'
        pairs=(('FIR',bm.fir_conflicts,hm.fir_conflicts),
               ('MATCH',bm.match_conflicts,hm.match_conflicts),
               ('cousin absolute',bm.absolute_conflicts,hm.absolute_conflicts),
               ('shared-side',bm.relative_conflicts,hm.relative_conflicts))
        items=['{} {} → {}'.format(name,b,a) for name,b,a in pairs if b or a]
        return '; '.join([raw]+(items or ['no positive segment/cousin conflicts counted']))

    def cautions(r,status,base,h):
        msg=[]
        if status!='Candidate to test':
            msg.append(status)
        if r.coordinate_review and status!='Verify map / search coverage':
            msg.append('verify map')
        if r.omitted_cuts:
            msg.append('{} cuts omitted'.format(r.omitted_cuts))
        if h.high_confidence and status!='Review high-confidence anchor':
            msg.append('black-font anchor would change')
        if r.anonymous:
            msg.append('anonymous phase labels')
        if h.tied_paths>1:
            msg.append('{} tied paths'.format(h.tied_paths))
        b,a=_direct_evidence(base.metrics),_direct_evidence(h.metrics)
        labels=('raw','FIR','positive MATCH','absolute cousin','shared-side')
        worse=[name for name,x,y in zip(labels,b,a) if y>x]
        if worse:
            msg.append('NEW conflicts: '+', '.join(worse))
        residual=[str(v)+' '+name for name,v in zip(labels,a) if v]
        if residual:
            msg.append('remaining: '+', '.join(residual))
        return '; '.join(msg) or 'Test on a copy'

    lines=['## Action-oriented summary','',
           '**{} priority investigations; {} other correction proposals; {} unresolved flagged blocks.**'.format(
               len(major),len(other),len(unresolved)),
           '', 'Start with the highest evidence reductions below. Priority means investigation, not permission to edit or a calibrated probability. '
           'Priority investigations remove at least ten minimum incompatible calls and at least half the original calls, or reduce positive FIR/MATCH conflicts without worsening other direct observations. '
           'These are explicit triage thresholds, not genetic significance tests. Raw calls are correlated; FIR/MATCH/cousin counts are interval/pair constraints, not independent observations. '
           'Map uncertainty and black-font anchors are always shown, even for a large improvement.',
           '', '### 1. Priority investigations — most evidence to reconcile','']
    header=['| Location | Test this assignment / RP hypothesis | Evidence (H0 → proposed) | Review before editing |',
            '|---|---|---|---|']
    def append_rows(rows):
        lines.extend(header)
        for r,status,gain,base,h,delta,alt in rows:
            lines.append('| **{}** | {} | {} | {} |'.format(t(location(r)),t(changes(r,h)),
                        t(evidence(r,base,h)),t(cautions(r,status,base,h))))
            if alt is not None:
                lines.append('| ↳ {} alternative | {} | {} | {} |'.format(t(alt.family.split(' ')[0]),
                    t(changes(r,alt)),t(evidence(r,base,alt)),t(
                        'Competing family, cost {:.2f} vs {:.2f}; {}'.format(alt.metrics.cost,h.metrics.cost,
                            cautions(r,'Alternative to compare',base,alt)))))
    if major:
        append_rows(major)
    else:
        lines.append('No proposal meets the substantial-evidence triage threshold.')
    lines.extend(['','### 2. Other proposed corrections / possible RPs',''])
    if other:
        append_rows(other)
    else:
        lines.append('None with an observed evidence improvement and a primary score gain of at least 0.25.')
    lines.extend(['','### 3. Unresolved evidence — inspect, do not assume the phase is wrong',''])
    if unresolved:
        lines.extend(['| Location | Evidence if retained | Reason / next check |','|---|---|---|'])
        # Keep the front page short. Every other review remains in the
        # numerically ordered detailed report.
        for r,status,gain,base,h,delta,alt in unresolved[:12]:
            reason=cautions(r,status,base,base)
            if base.boundary_reviews:
                reason+='; '+changes(r,base)
            lines.append('| {} | {} | {} |'.format(t(location(r)),t(evidence(r,base,base)),t(reason)))
        if len(unresolved)>12:
            lines.append('')
            lines.append('{} additional unresolved blocks are retained in the detailed report.'.format(len(unresolved)-12))
    else:
        lines.append('No additional block passes the unresolved-evidence attention threshold.')
    lines.extend(['','A retained assignment is not a proof of correctness. Internal and boundary RP suggestions only cover the candidate grid tested; '
                  'a short, undetected terminal FIR or a missing marker breakpoint may remain unresolved. Confirm segment and cousin evidence before editing.',''])
    return lines


def format_markdown_report(result):
    """Render structured findings and alternatives; no workbook access/writes."""
    from html import escape

    def t(value):
        return escape(str(value),quote=False).replace('|','&#124;').replace('\n',' ')

    def bp(a,b):
        return '{:,}–{:,}'.format(a,b)

    def tie_count(n):
        return '≥1 billion' if n>=10**9 else str(n)

    def matrix(review,path):
        # Coalesce states into consecutive genomic runs, preserving the
        # exact genomic limits of each proposed change.
        runs=[]
        for (a,b),state in zip(review.intervals,path):
            if runs and runs[-1][2]==state:
                runs[-1]=(runs[-1][0],b,state)
            else:
                runs.append((a,b,state))
        return [
            '| Sibling / track | Cell | Current | '+' | '.join(bp(a,b)+' bp' for a,b,_ in runs)+' |',
            '|---|---|---|'+'---|'*len(runs),
            *['| {} {} | {} | {} | {} |'.format(t(name),t(side),addr,
                 t('unassigned' if review.current[i]<0 else review.labels[i][review.current[i]]),
                 ' | '.join(t(review.labels[i][(state>>i)&1]) for _,_,state in runs))
               for i,(name,side,addr) in enumerate(review.tracks)]]

    def affected_pairs(review,base,best):
        names={name:i//2 for i,(name,side,addr) in enumerate(review.tracks)}
        def sharing(state,pair):
            i,j=(2*names[n] for n in pair)
            return sum(((state>>(i+k))&1)==((state>>(j+k))&1) for k in (0,1))
        def pct(v):
            return 'not supplied' if v is None else '{:.0%}'.format(v)
        labels=('NIR','HIR','FIR')
        rows=[]
        for i,pair,match,fir in review.pair_evidence:
            x,y=sharing(base.states[i],pair),sharing(best.states[i],pair)
            if x!=y:
                a,b=review.intervals[i]
                rows.append('| {} | {} | {} | {} | {} → {} |'.format(
                    bp(a,b),t(' / '.join(pair)),pct(match),pct(fir),labels[x],labels[y]))
        return rows

    reviews=sorted(result.correction_reviews,key=lambda r:(_chromosome_order(r.sheet),r.start))
    lines=['# Visual phasing — correction review','',
           '**{} chromosomes · {} errors · {} warnings · {} local reviews · {} provisional fills**'.format(
               len(result.stats),result.errors,result.warnings,len(reviews),len(result.refinement_edits)),
           '',
           'The original workbook is the primary input. These are **review-only hypotheses**, not confirmed crossovers or automatic corrections. '
           'Only the existing conservative blank-cell refinement can write to a new workbook. Scores are heuristic costs (lower is better), not probabilities. Long intervals or many SNPs can have larger score changes; gains are not comparable confidence percentages.',
           '']
    lines.extend(_format_action_summary(reviews,t))
    lines.extend(['## All reviewed blocks (chromosome order)',''])
    if reviews:
        lines.extend(['| Location | Core (bp) | Lowest-cost family | Gain vs retain | Review status |',
                      '|---|---:|---|---:|---|'])
        for r in reviews:
            status,gain,base,best=_review_status(r)
            lines.append('| {} {} | {} | {} | {:.2f} | {} |'.format(t(r.sheet),r.column,bp(r.start,r.end),
                         t(best.family),gain,t(status)))
    else:
        lines.append('No mapped conflicting or incomplete blocks selected for local correction search. See the findings and input coverage below.')
    lines.extend(['','## Correction hypotheses by interval','',
                  'H0 retains existing assignments and optimally completes unknown tracks. H1 changes one known track for the whole core; '
                  'H2 changes two or more. H6/H7 allow one/two internal track switches on the common candidate grid. '
                  'H3–H5 are boundary-review actions derived from those paths (remove, relocate, or reattribute); they are not independently optimized families. '
                  'A tie is an unresolved alternative, not an independent vote. Positive numeric matches and optional raw SNPs are evidence; '
                  'absence of a reported match or FIR is weak evidence, not proof of NIR/HIR.'])
    for r in reviews:
        status,gain,base,best=_review_status(r)
        lines.extend(['','### {} {} — {} bp'.format(t(r.sheet),r.column,bp(r.start,r.end)),'',
                      '**{}** · {} raw loci · {} scoring intervals'.format(status,r.marker_count,len(r.intervals)),
                      '', '**Triggered by:** '+', '.join(t(x) for x in r.reasons),
                      '', '**Context:** left: {}; right: {}.'.format(t(r.left_context),t(r.right_context))])
        if r.anonymous:
            lines.append('Grandparent names unavailable: maternal/paternal A/B are arbitrary relative labels. Do not copy them as named assignments.')
        if r.coordinate_review:
            lines.append('**Caution:** provisional coordinate or palette/layout mapping. Verify positions before editing.')
        if r.omitted_cuts:
            lines.append('**Caution:** {} candidate cuts omitted by the bounded search; localization is incomplete.'.format(r.omitted_cuts))
        lines.extend(['','| Hypothesis | Cost | Gain vs H0 | Sensitivity cost¹ | Raw changes² | FIR conflicts² | Positive MATCH conflicts² | Tied paths |',
                      '|---|---:|---:|---:|---:|---:|---:|---:|'])
        for h in r.hypotheses:
            m=h.metrics
            lines.append('| {} | {:.2f} | {:+.2f} | {:.2f} | {} | {} | {} | {} |'.format(
                t(h.family),m.cost,base.metrics.cost-m.cost,m.sensitivity_cost,m.raw_calls,m.fir_conflicts,
                m.match_conflicts,tie_count(h.tied_paths)))
        lines.extend(['','¹ Same proposed path rescored with softer provisional anchors, half-weight relative evidence, no absent-match penalty and fixed transition cost. '
                      'Best sensitivity-family costs: '+ '; '.join('{} {:.2f}'.format(t(k.split(' ')[0]),v) for k,v in r.sensitivity_best)+'.',
                      '² Minimum incompatible genotype calls; table conflicts are interval/pair counts, not independent samples.'])
        affected=affected_pairs(r,base,best)
        if affected:
            lines.extend(['','**Sibling comparisons changed by the lowest-cost example:**','',
                          '| Interval (bp) | Pair | Saved MATCH | Saved FIR | Assigned H0 → proposed |',
                          '|---|---|---:|---:|---|',*affected])
        for h in r.hypotheses:
            m=h.metrics
            lines.extend(['','<details'+(' open' if h is best or h is base else '')+'>',
                          '<summary>{} — cost {:.2f}; {} optimal path(s)</summary>'.format(t(h.family),m.cost,tie_count(h.tied_paths)),
                          '', '**Representative assignment path (not necessarily unique):**','',*matrix(r,h.states),'',
                          '**Cost decomposition:** positive/weak numeric {:.2f}; absent-match {:.2f}; raw {:.2f}; absolute relative-to-grandparent {:.2f}; '
                          'shared-side relative {:.2f}; change to existing assignment {:.2f}; crossover prior {:.2f}; RP label {:.2f}.'.format(
                              m.table_cost,m.absence_cost,m.raw_cost,m.absolute_cost,m.relative_cost,m.assignment_cost,m.transition_cost,m.rp_label_cost),
                          '', '**Other observed conflicts:** excess FIR / reported HIR {}; absent MATCH {}; cousin absolute {}; shared-side {}.'.format(
                              m.weak_hir_conflicts,m.no_match_conflicts,m.absolute_conflicts,m.relative_conflicts)])
            if h.high_confidence:
                lines.extend(['','**Black-font anchor would change — do not apply without independent review.**'])
            if h.changes:
                lines.extend(['','**Cells to review if testing this path:**','',
                              '| Cell | Genomic interval (bp) | Current | Proposed |','|---|---:|---|---|'])
                lines.extend('| {} | {} | {} | {} |'.format(addr,bp(a,b),t(old),t(new)) for addr,a,b,old,new in h.changes)
            if h.switches:
                lines.extend(['','**Potential internal RP(s):**'])
                lines.extend('- Near {:,} bp; marker bracket {} bp — {}.'.format(cut,bp(lo,hi),t(', '.join(tracks))) for cut,lo,hi,tracks in h.switches)
                lines.append('Bracket shows nearby sampled markers (or core limits without raw data), not a confidence interval. Two switches at the same cut are not resolved separate events.')
            if h.boundary_reviews:
                lines.extend(['','**Existing RP label(s) to review:**'])
                lines.extend('- {}: {} — {} → {}; boundary gap {} bp.'.format(addr,t(action),t(old),t(new),bp(a,b))
                             for addr,action,old,new,a,b in h.boundary_reviews)
            for i,path in enumerate(h.alternatives,2):
                lines.extend(['','Equally scored example {}:'.format(i),'',*matrix(r,path)])
            if h.tied_paths>1+len(h.alternatives):
                lines.extend(['','Other equal-cost paths are not enumerated.'])
            lines.extend(['','</details>',''])
    lines.extend(['','## Workbook changes (new copy only)',''])
    if result.refinement_edits:
        lines.extend(['| Sheet | Cell | Provisional fill | Margin |','|---|---|---|---:|'])
        lines.extend('| {} | {} | {} | {:.3f} |'.format(t(f.sheet),f.address,t(f.label),f.margin) for f in result.refinement_edits)
    else:
        lines.append('No blank-cell fills proposed. No existing assignment or RP changed by the correction evaluator.')
    lines.extend(['','## Chromosome coverage','',
                  '| Sheet | Blocks | Incomplete boundaries | Numeric checks | Graphics checks | Raw SNP tests | Errors | Warnings |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|'])
    for s in sorted(result.stats,key=lambda s:_chromosome_order(s.name)):
        local=[i for i in result.issues if i.sheet==s.name]
        lines.append('| {} | {} | {} | {} | {} | {} | {} | {} |'.format(t(s.name),s.blocks,s.incomplete,s.table_tests,
                     s.pair_tests,s.snp_tests,sum(i.level=='ERROR' for i in local),sum(i.level=='WARNING' for i in local)))
    lines.extend(['','## Original checker findings',''])
    for sheet in sorted({i.sheet for i in result.issues},key=lambda sheet:((-1,'') if not sheet else _chromosome_order(sheet))):
        findings=[i for i in result.issues if i.sheet==sheet]
        lines.extend(['','<details>','<summary>{} — {} findings</summary>'.format(t(sheet or 'General'),len(findings)),
                      '', '| Severity | Location | Check | Explanation |','|---|---|---|---|'])
        lines.extend('| {} | {} | {} | {} |'.format(t(i.level),t(i.location),t(i.code),t(i.message)) for i in findings)
        lines.extend(['','</details>'])
    if not result.issues:
        lines.append('No inconsistencies found in the checks performed.')
    lines.extend(['','## Input and inference notes','',
                  '<details>','<summary>Full diagnostic notes</summary>','', '~~~text', *[str(n).replace('~~~','~ ~ ~') for n in result.notes], '~~~','','</details>',''])
    return '\n'.join(lines)



def write_refined_copy(source, output, fills):
    """Write only planned blank cells and their provisional styles.

    Original ZIP members other than changed worksheets/styles remain identical.
    No openpyxl re-save, which could discard embedded graphics or controls.
    """
    source,output=Path(source),Path(output)
    if source.resolve()==output.resolve():
        raise ValueError('The refinement output must be a new workbook')
    if output.suffix.lower()!='.xlsx':
        raise ValueError('The refinement output must have .xlsx extension')
    # Exclusive creation prevents overwriting any previous review.
    with output.open('xb'):
        pass
    try:
        if not fills:
            shutil.copyfile(source,output)
            return
        with zipfile.ZipFile(source) as z:
            parts={name:z.read(name) for name in z.namelist()}
        mapping=sheets(parts)
        styles=ET.fromstring(parts['xl/styles.xml'])
        fonts=child(styles,'fonts'); xfs=child(styles,'cellXfs')
        cache={}
        for sheet in sorted({f.sheet for f in fills}):
            path=mapping[sheet]; root=ET.fromstring(parts[path]); data=child(root,'sheetData')
            for f in [f for f in fills if f.sheet==sheet]:
                from openpyxl.utils.cell import coordinate_from_string, column_index_from_string
                letter,number=coordinate_from_string(f.address)
                col=column_index_from_string(letter)
                row=next((r for r in data if r.get('r')==str(number)),None)
                if row is None:
                    raise ValueError('Planned fill lacks an existing phase row: '+f.address)
                cell=next((c for c in row if c.get('r')==f.address),None)
                if cell is None:
                    cell=ET.Element(q('c'),r=f.address)
                    index=next((i for i,c in enumerate(row) if c.tag==q('c') and column_index_from_string(coordinate_from_string(c.attrib['r'])[0])>col),len(row))
                    row.insert(index,cell)
                if any(c.tag != q('v') or (c.text or '').strip() for c in cell):
                    raise ValueError('Planned fill would overwrite an existing XML cell: '+f.address)
                for c in list(cell):
                    cell.remove(c)
                old=int(cell.get('s','0')); key=(old,f.fill_id)
                if key not in cache:
                    xf=deepcopy(xfs[old]); font=deepcopy(fonts[int(xf.get('fontId','0'))])
                    color=font.find(q('color'))
                    if color is None:
                        color=ET.SubElement(font,q('color'))
                    color.attrib.clear(); color.set('rgb','FFFFFFFF')
                    fontid=next((i for i,x in enumerate(fonts) if ET.tostring(x)==ET.tostring(font)),None)
                    if fontid is None:
                        fontid=len(fonts); fonts.append(font)
                    xf.set('fontId',str(fontid)); xf.set('fillId',str(f.fill_id))
                    xf.set('applyFont','1'); xf.set('applyFill','1')
                    cache[key]=len(xfs); xfs.append(xf)
                cell.set('s',str(cache[key])); cell.set('t','inlineStr')
                ET.SubElement(ET.SubElement(cell,q('is')),q('t')).text=f.label
            parts[path]=serialize(root,parts[path])
        fonts.set('count',str(len(fonts))); xfs.set('count',str(len(xfs)))
        parts['xl/styles.xml']=serialize(styles,parts['xl/styles.xml'])
        write_archive(output,parts)
    except BaseException:
        output.unlink(missing_ok=True)
        raise
