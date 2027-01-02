"""CLI/profile parity, validation, aliases, and non-executing previews."""
import json
from pathlib import Path

import pytest

from tools.checker_options import CheckerRunOptions, defaults, load_profile, save_profile, values_to_argv
from tools.visual_phasing_checker import build_parser


def options(tmp_path, **overrides):
    path = tmp_path / 'DNA family ü with spaces.xlsx'
    path.touch()
    values = defaults()
    values.update(input=str(path), log=str(tmp_path / 'report.md'))
    values.update(overrides)
    return CheckerRunOptions(values)


def test_cli_defaults_and_full_argument_roundtrip(tmp_path):
    selected = options(tmp_path, check_only=True, unphased=True, no_hypotheses=True,
        no_images=True, no_table_check=True, strict=True, name_column='G', first_segment_column='AA',
        rp_row=9, first_sibling_row=11, siblings=4, stride=3, digit_width=7.5,
        rp_axis='physical', rp_group_bp=123, segment_join_bp=5, rp_pad_bp=0,
        snp_cluster_bp=600, snp_min_cluster=2, cousin_min_cm=8.5, cousin_min_snps=300,
        report_format='text', refine_transition_mode='fixed')
    resolved = selected.resolved()
    parsed = build_parser().parse_args(selected.argv())
    assert vars(parsed) == vars(resolved)
    assert parsed.name_column == 7 and parsed.first_segment_column == 27
    assert 'ü' in str(parsed.input) and parsed.output is None
    assert defaults()['refine_transition_mode'] == 'bherer_sex_specific'


def test_profiles_are_data_only_and_relative_to_profile(tmp_path):
    config = tmp_path / 'trusted config.py'
    sentinel = tmp_path / 'must-not-execute'
    config.write_text('from pathlib import Path\nPath({!r}).touch()'.format(str(sentinel)))
    profile = tmp_path / 'profile.json'
    selected = options(tmp_path, vp_config=str(config), config_only=True)
    save_profile(profile, selected)
    restored = load_profile(profile)
    assert restored.argv() == selected.argv()
    assert not sentinel.exists()
    profile.write_text(json.dumps({'version': 1, 'options': {'input': 'relative.xlsx', 'log': 'r.md'}}))
    restored = load_profile(profile)
    assert restored.values['input'] == str(tmp_path / 'relative.xlsx')
    assert restored.values['snp_min_cluster'] == 3


@pytest.mark.parametrize('value', [[], {'version': 99}, {'options': []}, {'options': {'unexpected': 1}},
    {'options': {'digit_width': -1}}, {'options': {'no_images': 'true'}},
    {'options': {'refine_transition_mode': 'unknown'}}])
def test_invalid_profile_is_rejected(tmp_path, value):
    path = tmp_path / 'bad.json'
    path.write_text(json.dumps(value))
    with pytest.raises((ValueError, TypeError)):
        load_profile(path)


@pytest.mark.parametrize('override', [dict(rp_row=0), dict(stride=1), dict(digit_width=float('nan')),
    dict(cousin_min_cm=-1), dict(cousin_min_snps=0), dict(snp_min_cluster=1), dict(snp_cluster_bp=0),
    dict(rp_group_bp=-1), dict(rp_axis='not-an-axis'), dict(config_only=True)])
def test_invalid_bounds_and_choices(tmp_path, override):
    with pytest.raises(ValueError):
        options(tmp_path, **override).resolved()


def test_collisions_and_unique_outputs(tmp_path):
    selected = options(tmp_path)
    first = selected.resolved()
    first.output.touch()
    first.log.write_text('previous report')
    second = selected.resolved()
    assert second.output != first.output and second.log != first.log
    assert first.log.read_text() == 'previous report'
    assert not second.output.exists()
    with pytest.raises(ValueError):
        options(tmp_path, log=selected.values['input']).resolved()
    with pytest.raises(ValueError):
        options(tmp_path, output=selected.values['log']).resolved()
    with pytest.raises(ValueError):
        options(tmp_path, output=str(first.output)).resolved()
    with pytest.raises(ValueError):
        options(tmp_path, check_only=True, output=str(tmp_path / 'other.xlsx')).resolved()


def test_hardlink_alias_and_case_collisions(tmp_path):
    selected = options(tmp_path)
    source = Path(selected.values['input'])
    alias = tmp_path / 'alias.md'
    alias.hardlink_to(source)
    with pytest.raises(ValueError):
        options(tmp_path, log=str(alias)).resolved()
    with pytest.raises(ValueError):
        options(tmp_path, log=str(source).upper()).resolved()


def test_optional_sources_and_exclusion(tmp_path):
    raw = tmp_path / 'raw.xlsx'
    raw.touch()
    with pytest.raises(ValueError, match='not both'):
        options(tmp_path, raw_snps=str(raw), dna_dir=str(tmp_path)).resolved()
    with pytest.raises(ValueError, match='Original DNA directory'):
        options(tmp_path, dna_dir=str(tmp_path / 'missing')).resolved()
    assert options(tmp_path, raw_snps=str(raw)).resolved().raw_snps == raw
    assert '--raw-snps' in values_to_argv(options(tmp_path, raw_snps=str(raw)).values)
