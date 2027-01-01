"""Regression coverage for chromosome-wide map-weighted transitions."""
from dataclasses import replace
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from vp_joint_inference import infer_chromosome, _genotype_cost
from vp_rp_pipeline import encode_genotypes
from vp_rp_priors import (
    TransitionPrior, build_transition_priors, candidate_brackets,
    recombination_fraction, relative_switch_cost, transition_prior_from_config,
)
from vp_recombination import DEFAULT_ARCHIVE, load_map_series

ROOT = Path(__file__).resolve().parents[1]
NAMES = ['A', 'B', 'C']


def row(a, b, states):
    return dict(start_bp=a, end_bp=b, pair_states=dict(zip(
        ['A-B','A-C','B-C'], states)))


def test_reference_normalization_and_strength():
    p = TransitionPrior(mode='bherer_sex_specific')
    assert relative_switch_cost(.01,p)[0] == pytest.approx(1)
    assert relative_switch_cost(.001,p)[0] > 1
    assert relative_switch_cost(.1,p)[0] < 1
    assert relative_switch_cost(0,p)[2] == p.minimum_cm
    assert relative_switch_cost(.1,replace(p,strength=0))[0] == 1
    assert recombination_fraction(.1) == pytest.approx(.0009990006663)
    with pytest.raises(ValueError):
        relative_switch_cost(-1,p)
    with pytest.raises(ValueError):
        transition_prior_from_config({'RP_TRANSITION_MODE':'bad'})


def test_raw_brackets_are_preserved_and_only_overlaps_partitioned():
    g = (np.array([10,20,30,40]),np.zeros((4,3),dtype=int))
    rows = candidate_brackets([20,30],g,(10,41))
    assert [r['bracket'] for r in rows] == [[10,20],[20,30]]
    assert not any(r['bracket_partitioned'] for r in rows)
    rows = candidate_brackets([13,17],g,(10,41))
    assert [r['bracket'] for r in rows] == [[10,15],[15,20]]
    assert all(r['bracket_partitioned'] for r in rows)
    rows = candidate_brackets([10,41],g,(1,50))
    assert all(r['bracket'] is None for r in rows)
    rows = candidate_brackets([25],g,(10,41),
        bridges=[dict(position_bp=25,start_bp=12,end_bp=38)])
    assert rows[0]['bracket'] == [12,38]


def test_weighted_forward_backward_and_ties_use_identical_edges():
    rows = [row(0,100,['FIR']*3),row(100,200,['UNKNOWN']*3),
            row(200,300,['FIR','HIR','HIR'])]
    legacy = infer_chromosome(rows,NAMES)
    assert legacy['events'][0]['assignment_ambiguous']
    weights = {100:{'weights':[.8,.9]},200:{'weights':[.2,.3]}}
    result = infer_chromosome(rows,NAMES,transition_priors=weights)
    event, = result['events']
    assert event['position_bp'] == 200
    assert event['changes'] == [{'sibling':'C','parent':'parent1'}]
    assert event['possible_siblings'] == ['C']
    assert not event['assignment_ambiguous']
    assert event['transition_cost'] == pytest.approx(.2)
    assert result['objective'] == pytest.approx(.2)
    assert result['candidate_reviews'][0]['possible_event_counts'] == [0]
    with pytest.raises(ValueError,match='candidate boundary'):
        infer_chromosome(rows,NAMES,transition_priors={100:weights[100]})
    with pytest.raises(ValueError,match='nonnegative'):
        infer_chromosome(rows,NAMES,transition_priors={100:{'weights':[-1,1]},200:weights[200]})
    neutral = infer_chromosome(rows,NAMES,
        transition_priors={100:{'weights':[1,1]},200:{'weights':[1,1]}})
    assert neutral['intervals'] == legacy['intervals']
    assert neutral['objective'] == legacy['objective']


def test_large_family_map_search_remains_approximate():
    names = ['K'+str(i) for i in range(8)]
    pairs = [a+'-'+b for a,b in combinations(names,2)]
    first = dict(start_bp=0,end_bp=100,pair_states=dict.fromkeys(pairs,'FIR'))
    second = dict(start_bp=100,end_bp=200,
                  pair_states={p:'HIR' if p.endswith('-K7') else 'FIR' for p in pairs})
    r = infer_chromosome([first,second],names,beam_width=8,
                        transition_priors={100:{'weights':[.5,1.0]}})
    assert r['search'] == 'bounded_beam'
    assert r['events'][0]['possible_siblings'] == ['K7']


def test_shipped_map_all_autosomes_and_outside_fallback():
    author_maps = [load_map_series(DEFAULT_ARCHIVE,s) for s in ('female','male','sexavg')]
    assert all(set(m)==set(range(1,23)) for m in author_maps)
    p = TransitionPrior(mode='bherer_sex_specific')
    positions = np.array([1,10,20,51377163,51379893,51530693])
    g=(positions,np.zeros((len(positions),3),dtype=int))
    result=build_transition_priors(19,[10,51379893],g,(1,51530694),p)
    assert result is not None
    assert result[10]['map_status']=='outside_map_range'
    assert result[10]['weights']==[1.0,1.0]
    assert result[51379893]['map_status']=='available'
    assert result[51379893]['parent1_cm']>result[51379893]['parent2_cm']
    assert result[51379893]['weights'][0]<result[51379893]['weights'][1]
    with pytest.raises((OSError,ValueError)):
        replace(p,archive_path='not_a_real_map_archive').load()


def test_application_and_cli_use_the_same_map_prior(tmp_path):
    from conftest import ENGINE_PATH
    from test_graphics import make_inputs, run_engine
    inputs, output, maps=make_inputs(tmp_path)
    run_engine(tmp_path,inputs,output,maps,'seed',False,rp_set_rules='improved')
    cfg=tmp_path/'seed_config.py'
    cfg.write_text(cfg.read_text().replace("EXCEL_FILE_NAME = 'seed'",
        "EXCEL_FILE_NAME = 'mapped'")+"\nRP_TRANSITION_MODE = 'bherer_sex_specific'\n")
    proc=subprocess.run([sys.executable,str(ENGINE_PATH),str(cfg)],cwd=ROOT,
        capture_output=True,text=True,timeout=120)
    assert proc.returncode==0,proc.stdout+proc.stderr
    app=json.loads((output/'mapped_rp_decisions.json').read_text())
    assert app['algorithm']=='chromosome_wide_inference'
    assert app['chromosome_inferences']
    for r in app['chromosome_inferences'].values():
        assert r['transition_prior_model']['mode']=='bherer_sex_specific'
        assert all('transition_prior' in ev for ev in r['candidate_reviews'])
    report=tmp_path/'diagnostic'
    proc=subprocess.run([sys.executable,str(ROOT/'tools/infer_rp_chromosomes.py'),
        '--config',str(cfg),'--decisions',str(output/'mapped_rp_decisions.json'),
        '--output',str(report)],cwd=ROOT,capture_output=True,text=True,timeout=120)
    assert proc.returncode==0,proc.stdout+proc.stderr
    cli=json.loads((report/'inference.json').read_text())
    for chrom,r in cli['chromosomes'].items():
        expected=app['chromosome_inferences'][chrom]
        assert r['events']==expected['events']
        assert r['objective']==expected['objective']
        assert r['transition_prior_model']==expected['transition_prior_model']


def test_chr19_european_raw_window_if_supplied():
    raw=os.getenv('VP_BHERER_TEST_RAW')
    archive=os.getenv('VP_BHERER_EUR_MAP')
    if not raw or not archive:
        pytest.skip('Set VP_BHERER_TEST_RAW and VP_BHERER_EUR_MAP for private raw regression')
    # The checker is intentionally not a dependency of the decoder itself.
    from tools.visual_phasing_checker import load_raw_snp_triplets
    names=['Diane','Tom','Ray']
    ms,_,_=load_raw_snp_triplets(raw,names,{19})
    ms=[m for m in ms[19] if 51136844<=m.position<=51699614]
    assert len(ms)==225
    pos=np.array([m.position for m in ms])
    frame=pd.DataFrame([{n+'_'+side:m.calls[i][j] for i,n in enumerate(names)
                         for j,side in enumerate(('a','b'))} for m in ms])
    g=(pos,encode_genotypes(frame,names))
    before={'Diane-Tom':'HIR','Diane-Ray':'NIR','Tom-Ray':'HIR'}
    after={'Diane-Tom':'FIR','Diane-Ray':'HIR','Tom-Ray':'HIR'}
    rows=[dict(start_bp=int(pos[0]),end_bp=int(pos[25]),pair_states=before),
          dict(start_bp=int(pos[25]),end_bp=int(pos[-25]),pair_states=dict.fromkeys(before,'UNKNOWN')),
          dict(start_bp=int(pos[-25]),end_bp=int(pos[-1])+1,pair_states=after)]
    candidates=pos[1:].tolist()
    prior=TransitionPrior('bherer_sex_specific',archive)
    costs=build_transition_priors(19,candidates,g,(rows[0]['start_bp'],rows[-1]['end_bp']),prior)
    r=infer_chromosome(rows,names,candidates,g,transition_priors=costs)
    mismatch=0
    for cell in r['intervals']:
        a,b=np.searchsorted(pos,[cell['start_bp'],cell['end_bp']])
        mismatch+=_genotype_cost([cell['inheritance_code']],3,g[1][a:b])[0]
    assert mismatch==0
    assert [e['changes'][0]['sibling'] for e in r['events']]==['Ray','Tom']
    assert [e['transition_prior']['bracket'] for e in r['events']]==[
        [51377163,51379893],[51525703,51530693]]
