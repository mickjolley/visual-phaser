"""Conservative named-grandparent refinement on existing phase columns.

The checker remains read-only. This module plans provisional fills and review
findings, then writes only approved blank-cell edits to a separate XLSX.
No RP columns or populated assignments are changed automatically.
"""
from dataclasses import dataclass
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
    backward = [None] * len(forward)
    backward[-1] = np.zeros_like(forward[-1])
    for i in range(len(edges)-1, -1, -1):
        backward[i] = (edges[i] + emissions[i+1] + backward[i+1]).min(axis=1)
    score = float(forward[-1].min())
    return score, np.stack(forward)+np.stack(backward)-score, forward, backward


def plan_sheet(view, layout, end, palette, cores, tables, markers, states, result,
               prior, *, allow_fills=True):
    """Score named states without complementing a parental bit vector.

    Two sensitivity runs ignore weak absence evidence and the map/RP-label
    preference. Auto-fills need a unique, well-separated color in both runs,
    independent local positive table or raw evidence, and a stable mapped core.
    Populated cells are always review only.
    """
    # Avoid a circular import when the checker is run as a standalone script.
    try:
        from .visual_phasing_checker import (SIDES, clean, gp_name, IGNORE, parse_rp,
            merge_bp_intervals, snp_genotype_cost, state_pattern, fit_snp_path)
    except ImportError:
        from visual_phasing_checker import (SIDES, clean, gp_name, IGNORE, parse_rp,
            merge_bp_intervals, snp_genotype_cost, state_pattern, fit_snp_path)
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
        for col in run:
            core=coremap[col]; size=(core.end-core.start+1)/750000.0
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
                    workbook+=weight*wrong
                    weak+=(weight if weight==8.0 else 0.5)*wrong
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
            full.append(workbook+strong+absence)
            conservative.append(weak+strong)
            independent.append(strong)
            evidence.append(observed)
            local_data.append(supported)
        edges=[]; alt_edges=[]
        for left,right in zip(run,run[1:]):
            expected,problem=parse_rp(ws.cell(layout.rp_row,left).value,layout.names)
            edge=base_edge.astype(float)
            a,b=coremap[left].end,coremap[right].start
            if prior.mode!='fixed' and a<b:
                distances=[]
                for series in prior.series:
                    bp,cm=maps[series][coremap[left].chromosome]
                    if a<bp[0] or b>bp[-1]:
                        break
                    distances.append(float(np.interp(b,bp,cm)-np.interp(a,bp,cm)))
                if len(distances)==2:
                    weights=[relative_switch_cost(d,prior)[0] for d in distances]
                    edge=weights[0]*maternal+weights[1]*paternal
                    used_map+=1
            if expected and not problem:
                expected_bits=np.array([name in expected for name in layout.names])
                edge=edge+.25*np.count_nonzero(changed_sibling!=expected_bits,axis=2)
            edges.append(edge)
            alt_edges.append(base_edge)
        score,margins,fwd,bwd=decoded_margins(full,edges)
        score2,alts,_,_=decoded_margins(conservative,alt_edges)
        result.notes.append('  {} {}–{}: {} named states; map-weighted boundaries={}; objective {:.3f}; sensitivity {:.3f}.'.format(
            ws.title,ws.cell(layout.rp_row,run[0]).column_letter,ws.cell(layout.rp_row,run[-1]).column_letter,len(bits),used_map,score,score2))
        # A positive score gap must survive the alternate weighting model.
        # Also require independent data for that sibling and no contradiction
        # with the local independent evidence's own optimum.
        for j,col in enumerate(run):
            # Do not fill into a core with incompatible independent evidence
            # or a high-confidence assignment excluded by all best full paths.
            conflict_core = independent[j].min()>1e-8
            for i,(color,confidence,cell) in enumerate(evidence[j]):
                if color is not None and confidence=='high' and clean(cell.value):
                    if margins[j][bits[:,i]==choices[i].index(color)].min()>1e-8:
                        conflict_core=True
            for i,(name,side,row) in enumerate(layout.tracks):
                color,confidence,cell=evidence[j][i]
                opts=[]
                for arr in (margins[j],alts[j]):
                    opts.append([float(arr[bits[:,i]==k].min()) for k in (0,1)])
                best=[int(np.argmin(o)) for o in opts]
                gap=min(abs(o[0]-o[1]) for o in opts)
                if best[0]!=best[1] or gap<0.25:
                    if color is None and not clean(cell.value):
                        result.add('INFO','REFINE_AMBIGUOUS',ws.title,cell.coordinate,'{} {}: both grandparent choices remain plausible under the sensitivity policy; left blank.'.format(name,side))
                    continue
                proposed=choices[i][best[0]]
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
                # Vertical or horizontal merged cells are never auto-edited.
                if any(cell.coordinate in merged for merged in view.ranges):
                    continue
                # No table/marker corroboration, no fill; do not infer from
                # only a penalty for an absent segment or an existing RP label.
                if (not allow_fills or conflict_core or tables.problems or name not in local_data[j] or proposed not in donors
                    or independent[j][bits[:,i]==best[0]].min()>1e-8):
                    continue
                fills.append(Fill(ws.title,cell.coordinate,label,proposed,donors[proposed],gap))
                result.add('INFO','REFINE_FILL',ws.title,cell.coordinate,
                    '{} {}: provisional {!r} in output copy (minimum score margin {:.3f}).'.format(name,side,label,gap))
        # If a fully assigned core has a cluster of incompatible raw calls,
        # compare every one-track switch and returning two-switch excursion
        # against the BEST constant genotype fit, not just the current phase.
        # This is targeted discovery, not an unrestricted all-marker decoder.
        for j,col in enumerate(run):
            rows=raw_local[j]
            state=tuple(x[0] for x in evidence[j])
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
        for j,(left,right) in enumerate(zip(run,run[1:])):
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
                    index=next((i for i,c in enumerate(row) if c.tag==q('c') and column_index_from_string(coordinate_from_string(c.get('r'))[0])>col),len(row))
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
