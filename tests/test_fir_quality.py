from copy import deepcopy
from itertools import combinations
from typing import Any

import numpy as np
import pytest

from vp_fir_quality import annotate_fir_quality
from vp_joint_inference import infer_chromosome


def example(flank_step=2, yellow_index=50):
    names = ['A','B','C']
    left = np.arange(0,1000,flank_step)
    middle = np.arange(1000,2000,10)
    right = np.arange(2001,3001,flank_step)
    positions = np.r_[left,middle,right]
    calls = np.tile([1,2,0],(len(positions),1))
    calls[len(left):len(left)+len(middle)] = [0,1,0]
    calls[len(left)+yellow_index] = [1,1,0]
    before = {'A-B':'HIR','A-C':'HIR','B-C':'NIR'}
    rows: list[dict[str, Any]] = [
        dict(start_bp=0,end_bp=1000,pair_states=before,nir_supported={'B-C':True}),
        dict(start_bp=1000,end_bp=2000,pair_states=dict(before,**{'A-C':'FIR'}),
             nir_supported={'B-C':False}),
        dict(start_bp=2000,end_bp=3000,pair_states=dict(before),nir_supported={'B-C':True})]
    return rows,names,(positions,calls)


def annotate(rows,names,genotypes):
    return annotate_fir_quality(rows,names,genotypes,[0,3000],[0,30],75,1)


def test_sparse_repair_created_fir_does_not_force_a_returning_crossover_pair():
    rows,names,genotypes=example()
    original=deepcopy(rows)
    annotated,reviews=annotate(rows,names,genotypes)
    review,=reviews
    assert review['repair_dependent'] and not review['raw_fir_supported']
    assert review['relative_density'] == pytest.approx(.2)
    assert not review['hard_anchor']
    assert rows==original
    assert annotated[1]['pair_states']['A-C']=='FIR'  # preserve observed scanner call
    original_result=infer_chromosome(rows,names,[1000,2000],genotypes)
    assert len(original_result['events'])==2
    result=infer_chromosome(annotated,names,[1000,2000],genotypes)
    assert not result['events']
    assert all(row['pair_states']==original[0]['pair_states'] for row in result['intervals'])


def test_direct_raw_fir_support_survives_sparse_spacing():
    rows,names,genotypes=example(yellow_index=20)
    _,reviews=annotate(rows,names,genotypes)
    review,=reviews
    assert review['raw_fir_supported']
    assert review['hard_anchor']


def test_dense_repair_created_island_is_not_dismissed_by_this_sparse_rule():
    rows,names,genotypes=example(flank_step=10)
    _,reviews=annotate(rows,names,genotypes)
    review,=reviews
    assert review['repair_dependent']
    assert review['relative_density']==pytest.approx(1)
    assert review['hard_anchor']


@pytest.mark.parametrize('reason',['different_flanks','unknown_island','no_nir_flank_support'])
def test_other_evidence_and_real_flank_changes_block_relaxation(reason):
    rows,names,genotypes=example()
    if reason=='different_flanks':
        rows[2]['pair_states']={'A-B':'FIR','A-C':'HIR','B-C':'HIR'}
    elif reason=='unknown_island':
        rows[1]['pair_states']['B-C']='UNKNOWN'
    else:
        genotypes[1][:,1]=1  # no opposite homozygotes in either flank
    _,reviews=annotate(rows,names,genotypes)
    assert reviews[0]['hard_anchor']


def test_raw_no_calls_do_not_count_towards_direct_fir_support():
    rows,names,genotypes=example(yellow_index=20)
    calls=genotypes[1]
    calls[550:570,0]=3
    _,reviews=annotate(rows,names,genotypes)
    assert not reviews[0]['raw_fir_supported']


def test_observation_subdivision_keeps_one_provenance_review():
    rows,names,genotypes=example()
    rows[1:2]=[dict(rows[1],end_bp=1500),dict(rows[1],start_bp=1500)]
    annotated,reviews=annotate(rows,names,genotypes)
    assert len(reviews)==1
    assert annotated[1]['fir_evidence']==annotated[2]['fir_evidence']


@pytest.mark.parametrize('count',[4,6,8])
def test_all_pairings_are_reviewed_for_larger_sibling_sets(count):
    rows,_,(positions,calls)=example()
    names=['K'+str(i) for i in range(count)]
    calls=np.c_[calls,np.tile(calls[:,0,None],(1,count-3))]
    m,p=[0,1,0]+[0]*(count-3),[0,0,1]+[0]*(count-3)
    before={names[a]+'-'+names[b]:('NIR','HIR','FIR')[int(m[a]==m[b])+int(p[a]==p[b])]
            for a,b in combinations(range(count),2)}
    middle=dict(before)
    affected=[]
    for a,b in combinations(range(count),2):
        if 2 in (a,b) and (b if a==2 else a)!=1:
            name=names[a]+'-'+names[b]
            middle[name]='FIR'
            affected.append(name)
    rows[0]['pair_states']=before
    rows[1]['pair_states']=middle
    rows[2]['pair_states']=dict(before)
    _,reviews=annotate(rows,names,(positions,calls))
    selected={r['pair']:r for r in reviews}
    assert all(not selected[name]['hard_anchor'] for name in affected)
    assert all(selected[name]['hard_anchor'] for name in selected if name not in affected)
