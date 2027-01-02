"""Shared checker grammar adapter, validation and data-only JSON profiles."""
import argparse
from dataclasses import dataclass, field
import json
import math
import os
from pathlib import Path


PATH_KEYS = ('input', 'log', 'output', 'raw_snps', 'dna_dir', 'vp_config',
             'cousin_constraints', 'refine_bherer_map', 'snp_map', 'write_snp_map')
PROFILE_VERSION = 1


def parser():
    try:
        from .visual_phasing_checker import build_parser
    except ImportError:
        from visual_phasing_checker import build_parser
    return build_parser()


def defaults():
    return {a.dest: a.default for a in parser()._actions if a.dest != 'help'}


def path_key(path):
    """Resolve symlinks and compare Windows aliases case-insensitively."""
    return str(Path(path).expanduser().resolve()).casefold()


def collide(a, b):
    if path_key(a) == path_key(b):
        return True
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def unique_path(path):
    path = Path(path)
    candidate, index = path, 2
    while candidate.exists():
        candidate = path.with_name('{}_{}{}'.format(path.stem, index, path.suffix))
        index += 1
    return candidate


def comparison_directory(report):
    report = Path(report)
    return report.with_name(report.stem + '_comparisons')


def unique_comparison_report(report):
    original, index = Path(report), 2
    report = original
    while report.exists() or comparison_directory(report).exists():
        report = original.with_name('{}_{}{}'.format(original.stem, index, original.suffix))
        index += 1
    return report


def validate_arguments(args, *, base=None, check_inputs=True):
    """Resolve one run snapshot; do not execute configs or create files."""
    args = argparse.Namespace(**vars(args))
    base = Path(base or Path.cwd()).resolve()
    for key in PATH_KEYS:
        value = getattr(args, key, None)
        if value is not None:
            path = Path(value).expanduser()
            setattr(args, key, (base / path if not path.is_absolute() else path).resolve())
    if args.input is None or args.input.suffix.lower() != '.xlsx':
        raise ValueError('Input must be an XLSX workbook')
    if args.log is None:
        raise ValueError('A report path is required')
    if args.raw_snps and args.dna_dir:
        raise ValueError('Choose --dna-dir or --raw-snps, not both')
    if args.config_only and not args.vp_config:
        raise ValueError('--config-only requires --vp-config')
    if (not math.isfinite(args.cousin_min_cm) or args.cousin_min_cm < 0 or args.cousin_min_snps < 1):
        raise ValueError('Invalid cousin cM/SNP thresholds')
    if min(args.rp_group_bp, args.segment_join_bp, args.rp_pad_bp) < 0:
        raise ValueError('numeric RP tolerances cannot be negative')
    if args.snp_cluster_bp < 1 or args.snp_min_cluster < 2:
        raise ValueError('invalid SNP cluster settings')
    if (args.stride < 2 or not math.isfinite(args.digit_width) or args.digit_width <= 0 or
            any(v is not None and v < 1 for v in (args.rp_row, args.first_sibling_row, args.siblings,
                                                 args.name_column, args.first_segment_column))):
        raise ValueError('invalid layout option')
    inputs = [getattr(args, k) for k in ('input', 'raw_snps', 'snp_map', 'vp_config',
                                       'cousin_constraints', 'refine_bherer_map') if getattr(args, k)]
    if check_inputs:
        for path in inputs:
            if not path.is_file():
                raise ValueError('Input file not found: {}'.format(path))
        if args.dna_dir and not args.dna_dir.is_dir():
            raise ValueError('Original DNA directory not found: {}'.format(args.dna_dir))
    refine = not args.check_only and not args.unphased
    if args.output and not refine:
        raise ValueError('--output requires phased refinement (not --check-only/--unphased)')
    if args.comparison_workbooks and args.unphased:
        raise ValueError('Comparison workbooks require assigned phase tracks (not --unphased)')
    if refine and args.output is None:
        args.output = unique_path(args.input.with_name(args.input.stem + '_refined.xlsx'))
    if args.output and (args.output.exists() or args.output.suffix.lower() != '.xlsx'):
        raise ValueError('--output must be a new .xlsx file')
    outputs = [p for p in (args.log, args.output, args.write_snp_map) if p]
    for index, output in enumerate(outputs):
        if any(collide(output, source) for source in inputs):
            raise ValueError('Output must not overwrite an input file: {}'.format(output))
        if any(collide(output, other) for other in outputs[index + 1:]):
            raise ValueError('Report, map and workbook outputs must be distinct')
        if output.exists() and '_raw_dna' in output.name.casefold():
            raise ValueError('Output must not overwrite DNA files')
    if args.write_snp_map and args.write_snp_map.exists():
        raise ValueError('SNP map output must be a new file')
    if args.log.exists():
        args.log = unique_path(args.log)
    if args.comparison_workbooks:
        args.log = unique_comparison_report(args.log)
    # Uniquifying reports must not introduce a new collision with another output.
    if any(collide(args.log, p) for p in (args.output, args.write_snp_map) if p):
        raise ValueError('Resolved report path collides with another output')
    return args


def prepare_output_directories(args):
    for path in (args.log, args.output, args.write_snp_map):
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)


def values_to_argv(values):
    """Use the real parser actions; shell quoting is never involved."""
    actions = {a.dest: a for a in parser()._actions if a.dest != 'help'}
    unknown = set(values) - set(actions)
    if unknown:
        raise ValueError('Unknown checker option(s): ' + ', '.join(sorted(unknown)))
    argv = []
    for key, action in actions.items():
        value = values.get(key, action.default)
        if value is None or value == '':
            continue
        flag = '--report' if key == 'log' else action.option_strings[0]
        if isinstance(action, argparse._StoreTrueAction):
            if not isinstance(value, bool):
                raise ValueError('{} must be true or false'.format(key))
            if value:
                argv.append(flag)
        else:
            if isinstance(value, (bool, dict, list)):
                raise ValueError('Invalid value for ' + key)
            argv.extend((flag, str(value)))
    return argv


@dataclass
class CheckerRunOptions:
    values: dict = field(default_factory=defaults)

    def resolved(self, *, base=None, check_inputs=True):
        grammar = parser()
        # argparse failures are validation errors for headless/GUI callers.
        try:
            args = grammar.parse_args(values_to_argv(self.values))
        except SystemExit as error:
            raise ValueError('Invalid checker options; see CLI help for accepted values') from error
        return validate_arguments(args, base=base, check_inputs=check_inputs)

    def argv(self, **kwargs):
        return values_to_argv(vars(self.resolved(**kwargs)))


def save_profile(path, options):
    path = Path(path).resolve()
    values = dict(options.values)
    for key in PATH_KEYS:
        if values.get(key):
            values[key] = str(Path(values[key]).expanduser().resolve())
    # Validate types/bounds without executing configs or requiring inputs to exist.
    validate_profile_values(values, path.parent)
    path.write_text(json.dumps({'version': PROFILE_VERSION, 'options': values}, indent=2,
                               default=str, ensure_ascii=False) + '\n', encoding='utf-8')


def validate_profile_values(values, base):
    merged = defaults()
    merged.update(values)
    probe = dict(merged)
    probe['input'] = probe.get('input') or str(Path(base) / 'not-selected.xlsx')
    # A profile can name prior outputs; existence is checked only at Run time.
    output = probe.get('output')
    probe['output'] = None
    CheckerRunOptions(probe).resolved(base=base, check_inputs=False)
    if output and Path(str(output)).suffix.lower() != '.xlsx':
        raise ValueError('Profile workbook output must have .xlsx extension')
    if output and (merged.get('check_only') or merged.get('unphased')):
        raise ValueError('Report-only profiles cannot request an output workbook')
    return merged


def load_profile(path):
    path = Path(path).resolve()
    payload = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(payload, dict) or payload.get('version', 1) != PROFILE_VERSION:
        raise ValueError('Unsupported checker profile version')
    values = payload.get('options', {})
    if not isinstance(values, dict):
        raise ValueError('Profile options must be an object')
    values = validate_profile_values(values, path.parent)
    for key in PATH_KEYS:
        if values.get(key):
            value = Path(values[key]).expanduser()
            values[key] = str((path.parent / value if not value.is_absolute() else value).resolve())
    return CheckerRunOptions(values)
