# -*- coding: utf-8 -*-
"""
Visual_Phaser.V1.3.3.py performs comparisons between siblings and cousins and
stores the results in a .xlsx file.

© 2026 Mick Jolley (mickj1948@gmail.com)

Optimized for speed using a Hybrid Multiprocessing + Multithreading Architecture.
- Multiprocessing: Distributes chromosome analysis across CPU cores.
- Multithreading: Handles concurrent file I/O (DNA loading) and image generation.

V1.3.3 preserves SNP mismatch evidence in graphics and uses genomic segment
and mismatch-cluster evidence for the experimental improved RP path. The legacy
selector and the underlying HIR/FIR scanner are preserved.
"""
import numpy as np
import pandas as pd
import sys
from itertools import combinations
import os
from openpyxl import Workbook
from openpyxl.styles import Border, Side, Alignment, PatternFill, Font
from openpyxl.utils.cell import column_index_from_string as cs
from openpyxl.utils import get_column_letter as cl
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing
import threading
import json
from openpyxl.cell.cell import Cell
from vp_graphics import display_mode, make_layout, first_covered_position, chromosome_image, scale_image, set_columns, add_image, add_rp_labels
from vp_workbook import write_layouts, read_cousin_layouts, append_workbook, write_archive

def confirm_reference_overwrite(path):
    """Ask the GUI (or console) for explicit, per-run replacement permission."""
    path = os.path.abspath(path)
    if os.environ.get('VP_GUI_RUN') == '1':
        print('[VP_OVERWRITE_REQUEST] '+json.dumps(path), flush=True)
        answer = sys.stdin.readline()
    else:
        print('A sibling reference already exists: '+path, flush=True)
        print('Overwrite replaces the entire workbook, including cousin comparisons and manual edits.', flush=True)
        try:
            answer = input('Type OVERWRITE to replace it, or press Enter to abort: ')
        except EOFError:
            answer = ''
    return answer.strip().lower() == 'overwrite'


def _load_runtime_config_module():
    """Load config from VP_CONFIG_PATH/argv when provided, else VP_configV1."""
    override_path = os.environ.get('VP_CONFIG_PATH', '').strip()
    if len(sys.argv) > 1:
        arg_path = str(sys.argv[1]).strip()
        if arg_path.lower().endswith('.py') and os.path.exists(arg_path):
            override_path = arg_path

    if override_path:
        import importlib.util
        cfg_path = os.path.abspath(override_path)
        spec = importlib.util.spec_from_file_location('VP_configV1_runtime', cfg_path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Could not load config file: {cfg_path}')
        cfg_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cfg_module)
        return cfg_module

    import VP_configV1 as cfg_module
    return cfg_module


_cfg = _load_runtime_config_module()
UNKNOWN_SNPS = getattr(_cfg, 'UNKNOWN_SNPS', 'legacy')
if UNKNOWN_SNPS not in ('legacy', 'improved'):
    raise ValueError("UNKNOWN_SNPS must be 'legacy' or 'improved'")
RP_SET_RULES = getattr(_cfg, 'RP_SET_RULES', 'legacy')
if RP_SET_RULES not in ('legacy', 'improved'):
    raise ValueError("RP_SET_RULES must be 'legacy' or 'improved'")
(
    FILES_PATH, WORKING_DIRECTORY, MAP_PATH, SIBLINGS, PHASED_FILES,
    EVIL_TWINS, COUSINS, CHROMOSOMES, EXCEL_FILE_NAME, SHOW_NO_MATCHES,
    CHROM_TRUE_SIZE, LINEAR_CHROMOSOME, MERGE_FILES, RESOLUTION,
    AUTO_REC_PNTS, ARP_TOLERANCE, AUTO_RP_ASSIGN, REPAIR_FILES,
    HIR_CUTOFF, FIR_CUTOFF, X_HIR_CUTOFF, X_FIR_CUTOFF,
    FIR_TABLES, SCALE_ON, FREEZE_COLUMN, LINUX_FONT_STRING,
    HIR_SNP_MIN, FIR_SNP_MIN, MM_DIST, NO_CALL, SAVE_SEG_FILES
) = [
    getattr(_cfg, name) for name in (
        'FILES_PATH', 'WORKING_DIRECTORY', 'MAP_PATH', 'SIBLINGS', 'PHASED_FILES',
        'EVIL_TWINS', 'COUSINS', 'CHROMOSOMES', 'EXCEL_FILE_NAME', 'SHOW_NO_MATCHES',
        'CHROM_TRUE_SIZE', 'LINEAR_CHROMOSOME', 'MERGE_FILES', 'RESOLUTION',
        'AUTO_REC_PNTS', 'ARP_TOLERANCE', 'AUTO_RP_ASSIGN', 'REPAIR_FILES',
        'HIR_CUTOFF', 'FIR_CUTOFF', 'X_HIR_CUTOFF', 'X_FIR_CUTOFF',
        'FIR_TABLES', 'SCALE_ON', 'FREEZE_COLUMN', 'LINUX_FONT_STRING',
        'HIR_SNP_MIN', 'FIR_SNP_MIN', 'MM_DIST', 'NO_CALL', 'SAVE_SEG_FILES'
    )
]

# Global cache to store loaded DNA data and a lock to manage concurrent access
worker_dna_cache = {}
cache_lock = threading.Lock()


def _looks_like_vcf(file_path):
    if str(file_path).lower().endswith('.vcf'):
        return True

    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as handle:
            for _ in range(20):
                line = handle.readline()
                if not line:
                    break
                stripped = line.strip()
                if stripped.startswith('##fileformat=VCF') or stripped.startswith('#CHROM'):
                    return True
    except OSError:
        return False

    return False

def _parse_vcf_file(file_path):
    header_columns = None
    separator = '\t'

    with open(file_path, 'r', encoding='utf-8', errors='ignore') as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith('#CHROM'):
                if '\t' in line:
                    header_columns = line.lstrip('#').split('\t')
                    separator = '\t'
                else:
                    header_columns = line.lstrip('#').split()
                    separator = r'\s+'
                break

    if not header_columns:
        return None

    if separator == '\t':
        raw = pd.read_csv(
            file_path,
            sep='\t',
            comment='#',
            header=None,
            names=header_columns,
            dtype=str,
            low_memory=False,
            keep_default_na=False,
        )
    else:
        raw = pd.read_csv(
            file_path,
            sep=r'\s+',
            comment='#',
            header=None,
            names=header_columns,
            dtype=str,
            low_memory=False,
            keep_default_na=False,
            engine='python',
        )

    if raw.empty:
        return None

    chrom_col = _pick_column(raw.columns, ['chrom', 'chromosome'])
    pos_col = _pick_column(raw.columns, ['pos', 'position'])
    id_col = _pick_column(raw.columns, ['id', 'rsid'])
    ref_col = _pick_column(raw.columns, ['ref'])
    alt_col = _pick_column(raw.columns, ['alt'])
    format_col = _pick_column(raw.columns, ['format'])

    if not all([chrom_col, pos_col, ref_col, alt_col]):
        return None

    df = pd.DataFrame({
        'chromosome': raw[chrom_col].astype(str),
        'position': raw[pos_col].astype(str),
        'rsid': raw[id_col].astype(str) if id_col else '',
    })

    # Default to REF/ALT for non-genotype VCF rows.
    ref_series = raw[ref_col].fillna('').astype(str)
    alt_first = raw[alt_col].fillna('').astype(str).str.split(',').str[0]
    df['allele1'] = ref_series
    df['allele2'] = alt_first

    if format_col and len(header_columns) > 9:
        sample_col = header_columns[9]
        format_tokens = raw[format_col].fillna('').astype(str).str.split(':')
        gt_index = format_tokens.apply(lambda toks: toks.index('GT') if 'GT' in toks else -1)
        sample_tokens = raw[sample_col].fillna('').astype(str).str.split(':')

        def decode_gt(gt_idx, sample_vals, ref_val, alt_val):
            if gt_idx < 0 or gt_idx >= len(sample_vals):
                return ref_val, alt_val.split(',')[0] if alt_val else ref_val

            gt = sample_vals[gt_idx].replace('|', '/').strip()
            choices = [ref_val] + alt_val.split(',')
            parts = gt.split('/')

            def pick(part):
                if not part or part == '.':
                    return ''
                if not part.isdigit():
                    return ''
                idx = int(part)
                if 0 <= idx < len(choices):
                    return choices[idx]
                return ''

            a1 = pick(parts[0]) if len(parts) > 0 else ''
            a2 = pick(parts[1]) if len(parts) > 1 else a1
            if not a1:
                a1 = ref_val
            if not a2:
                a2 = a1
            return a1, a2

        decoded = [
            decode_gt(gt_idx, sample_vals, ref_val, alt_val)
            for gt_idx, sample_vals, ref_val, alt_val in zip(
                gt_index.tolist(),
                sample_tokens.tolist(),
                ref_series.tolist(),
                raw[alt_col].fillna('').astype(str).tolist(),
            )
        ]
        df['allele1'] = [pair[0] for pair in decoded]
        df['allele2'] = [pair[1] for pair in decoded]

    # Populate missing IDs with chromosome-position token.
    missing_id = df['rsid'].isin(['', '.', 'nan', 'None'])
    df.loc[missing_id, 'rsid'] = (
        df.loc[missing_id, 'chromosome'].astype(str) + ':' + df.loc[missing_id, 'position'].astype(str)
    )

    return df

def _read_raw_dna_table(file_path):
    if _looks_like_vcf(file_path):
        vcf_df = _parse_vcf_file(file_path)
        if vcf_df is not None:
            return vcf_df

    def parsed_table_looks_usable(df):
        return df is not None and len(df.columns) >= 4

    # Try the common raw-DNA delimiters explicitly, then fall back to auto-detection.
    read_attempts = ['\t', ',']
    for sep in read_attempts:
        try:
            df = pd.read_csv(
                file_path,
                skip_blank_lines=True,
                comment='#',
                header=0,
                low_memory=False,
                dtype=str,
                keep_default_na=False,
                sep=sep,
            )
            if parsed_table_looks_usable(df):
                return df
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError, OSError, ValueError):
            continue

    try:
        df = pd.read_csv(
            file_path,
            skip_blank_lines=True,
            comment='#',
            header=0,
            low_memory=False,
            dtype=str,
            keep_default_na=False,
            sep=None,
            engine='python',
        )
        if parsed_table_looks_usable(df):
            return df
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError, OSError, ValueError):
        pass

    return None

def _pick_column(columns, aliases):
    normalized = {str(col).strip().lower(): col for col in columns}
    for alias in aliases:
        if alias in normalized:
            return normalized[alias]
    return None

def agnostic_load_individual_dna(ind, files_path, no_call_val, return_error=False):
    """
    Loads and pre-processes DNA for one individual from any supported raw DNA file.
    This parser is delimiter-agnostic (CSV/TAB) and schema-agnostic for common
    consumer DNA exports (Ancestry/23andMe/MyHeritage/FTDNA-like layouts).
    """
    file_names = os.listdir(files_path)
    candidates = [name for name in file_names if f"{ind}_raw_dna" in name]
    last_error = f"No matching '*{ind}_raw_dna*' file found in FILES_PATH."
    for filname in candidates:
        this_file = os.path.join(files_path, filname)
        try:
            raw = _read_raw_dna_table(this_file)
            if raw is None or raw.empty:
                last_error = f"{filname}: file could not be parsed or produced no rows."
                continue

            # Resolve columns by common aliases first.
            rsid_col = _pick_column(raw.columns, ['rsid', 'rs#', 'snp'])
            chrom_col = _pick_column(raw.columns, ['chromosome', 'chrom', 'chr'])
            pos_col = _pick_column(raw.columns, ['position', 'pos'])
            allele1_col = _pick_column(raw.columns, ['allele1'])
            allele2_col = _pick_column(raw.columns, ['allele2'])
            genotype_col = _pick_column(raw.columns, ['result', 'genotype', 'alleles', 'allele_pair'])

            # Fallback to column count if headers are non-standard.
            if rsid_col is None or chrom_col is None or pos_col is None:
                cols = list(raw.columns)
                if len(cols) >= 4:
                    rsid_col, chrom_col, pos_col = cols[0], cols[1], cols[2]
                    if len(cols) >= 5:
                        allele1_col, allele2_col = cols[3], cols[4]
                    else:
                        genotype_col = cols[3]
                else:
                    last_error = f"{filname}: missing required columns (need rsid/chromosome/position + alleles or genotype)."
                    continue

            df = pd.DataFrame({
                'rsid': raw[rsid_col].astype(str),
                'chromosome': raw[chrom_col].astype(str),
                'position': raw[pos_col].astype(str),
            })

            if allele1_col is not None and allele2_col is not None:
                df['allele1'] = raw[allele1_col]
                df['allele2'] = raw[allele2_col]
            elif genotype_col is not None:
                genotype = raw[genotype_col].fillna('').astype(str).str.strip().str.upper()
                genotype = genotype.str.replace(r'[^A-Z0-9-]', '', regex=True)
                df['allele1'] = genotype.str[0]
                df['allele2'] = genotype.str[1]
            else:
                last_error = f"{filname}: allele columns were not found and no genotype column was available."
                continue

            # Normalize chromosome labels from multiple vendor formats.
            df['chromosome'] = df['chromosome'].str.strip().str.upper().str.replace('CHR', '', regex=False)
            df['chromosome'] = df['chromosome'].replace({'X': '23', 'XY': '23', 'MT': 'M'})
            df = df.loc[~df['chromosome'].isin(['Y', 'M'])]
            df = df.loc[df['chromosome'].str.isnumeric()]
            df['chromosome'] = df['chromosome'].astype(int)

            # Keep only valid genomic positions.
            df['position'] = pd.to_numeric(df['position'], errors='coerce')
            df = df.dropna(subset=['position'])
            df['position'] = df['position'].astype(int)

            # Filter for valid genetic letters or the designated no-call value
            valid_alleles = ["A", "T", "C", "G", no_call_val]
            usable = df["allele1"].isin(valid_alleles) & df["allele2"].isin(valid_alleles)
            # Preserve filtered marker locations for graphics only. The genetic
            # input remains exactly the upstream set of usable rows.
            missing_coverage = list(df.loc[~usable, ['chromosome', 'position']].itertuples(index=False, name=None))
            df = df.loc[usable]

            if df.empty:
                last_error = f"{filname}: no usable autosomal rows after normalization/filtering."
                continue

            print(f"Loaded DNA file successfully: {filname} ({ind})", flush=True)
            loaded = df.sort_values(by='position').reset_index(drop=True)
            loaded.attrs['missing_coverage'] = missing_coverage
            result = (ind, loaded)
            if return_error:
                return result + (None,)
            return result
        except Exception as e:
            last_error = f"{filname}: {e}"

    if return_error:
        return ind, None, last_error
    return ind, None

def apply_conditions_vectorized(al1x, al2x, al1y, al2y, no_call_val, unknown_snps='legacy'):
    """
    Determines the match type (HIR, FIR, NIR) for a set of alleles using vectorized operations.
    - Limegreen: Fully Identical (Both alleles match on both chromosomes).
    - Yellow: Half Identical (At least one allele matches).
    - Crimson: No match (Different alleles on both chromosomes).
    """
    cond_nc = (al1x == no_call_val) | (al1y == no_call_val)
    cond_crimson = (al1x == al2x) & (al1y == al2y) & (al1x != al1y)
    cond_limegreen = ((al1x == al1y) & (al2x == al2y)) | ((al1x == al2y) & (al2x == al1y))

    res = np.full(al1x.shape, 'yellow', dtype=object)
    res[cond_limegreen] = 'limegreen'
    res[cond_crimson] = 'crimson'
    res[cond_nc] = 'limegreen' # Treat phased no-calls as limegreen for continuity
    if unknown_snps == 'improved':
        called = np.ones(al1x.shape, dtype=bool)
        for allele in (al1x, al2x, al1y, al2y):
            called &= np.isin(allele, ['A', 'C', 'G', 'T']) & (allele != no_call_val)
        res[~called] = 'grey'
    return res

def check_coordinate_consistency(dna_by_individual, sample_size=20000, tolerance=0.01, min_shared=100):
    """
    Verifies that all loaded individuals use the same genomic coordinate system.

    Everything downstream assumes GRCh37: min_map.txt is a build 37 map and
    chr_lens holds build 37 lengths. Nothing else checks that the input files
    agree. Because 'position' is part of the pair merge key, two files on
    different builds carry the same rsIDs at different coordinates, almost
    nothing joins, and the run reports that the two people share no DNA - with
    no error anywhere in the output.

    This compares the individuals pairwise on the rsIDs they share. A marker
    sitting at two different positions in two files means those files are not on
    a common coordinate system. That conclusion comes purely from the data, so
    it needs no build-reference table and cannot itself be wrong about a build.

    Returns a list of human-readable problems; empty when the input is consistent.
    """
    problems = []
    names = sorted(name for name, dna in dna_by_individual.items() if dna is not None and not dna.empty)

    for name_a, name_b in combinations(names, 2):
        # Duplicate rsIDs would inflate this comparison, so key on first occurrence.
        cols = ['rsid', 'chromosome', 'position']
        dna_a = dna_by_individual[name_a][cols].drop_duplicates(subset=['rsid', 'chromosome'])
        dna_b = dna_by_individual[name_b][cols].drop_duplicates(subset=['rsid', 'chromosome'])

        # Deterministic thinning keeps the check cheap on genome-scale files.
        stride = max(1, len(dna_a) // sample_size)
        dna_a = dna_a.iloc[::stride]

        shared = pd.merge(dna_a, dna_b, on=['rsid', 'chromosome'], suffixes=('_a', '_b'))
        if len(shared) < min_shared:
            problems.append(
                f"{name_a} and {name_b} share only {len(shared):,} markers by rsid. "
                f"These files may come from incompatible sources; comparisons between "
                f"them will be based on very little data."
            )
            continue

        disagreeing = (shared['position_a'] != shared['position_b'])
        fraction = disagreeing.mean()
        if fraction > tolerance:
            example = shared[disagreeing].iloc[0]
            problems.append(
                f"{name_a} and {name_b} disagree on the position of "
                f"{fraction:.1%} of the {len(shared):,} markers they share "
                f"(e.g. {example['rsid']} on chr{example['chromosome']}: "
                f"{int(example['position_a']):,} vs {int(example['position_b']):,}). "
                f"These files are on different genome builds. Visual Phaser assumes "
                f"GRCh37/hg19 throughout; convert them to a common build before "
                f"comparing, or the comparison will silently report no shared DNA."
            )

    return problems

def check_map_coverage(chrom, positions, dmap_positions):
    """
    Reports SNPs lying outside the span the genetic map actually covers.

    np.interp clamps rather than raising, so a position past either end of the
    map silently takes the boundary cM value. Segments there are measured short
    - or, when both endpoints fall outside, as exactly 0.0 cM and dropped below
    cutoff. Returns a warning string, or None when the map covers the data.
    """
    if len(dmap_positions) == 0:
        return f"Chromosome {chrom}: no genetic map data. Segment lengths cannot be calculated."
    if len(positions) == 0:
        return None

    map_lo, map_hi = dmap_positions[0], dmap_positions[-1]
    below = int(np.sum(positions < map_lo))
    above = int(np.sum(positions > map_hi))
    if not (below or above):
        return None

    parts = []
    if below:
        parts.append(f"{below:,} below {int(map_lo):,}")
    if above:
        parts.append(f"{above:,} above {int(map_hi):,}")
    return (
        f"Chromosome {chrom}: {' and '.join(parts)} - these SNPs fall outside the "
        f"genetic map. Segment lengths overlapping those regions are measured "
        f"against a clamped boundary value and will be understated."
    )

def scan_genomes_optimized(dm, chrom, hir_cutoff, fir_cutoff, hir_snp_min, fir_snp_min, mm_dist, dmap_positions, dmap_cms, unknown_snps='legacy'):
    """
    Identifies contiguous segments of matching DNA (HIR and FIR).
    Uses a genetic map (min_map.txt) to calculate distances in centiMorgans (cM).
    - dx: Half-identical regions (HIR)
    - ds: Fully-identical regions (FIR)
    """
    if unknown_snps == 'improved':
        # Skip UNKNOWN without adding support, extending endpoints or changing
        # the upstream state machine's treatment of observed mismatches.
        dm = dm.loc[dm['match'] != 'grey']
    matches = dm["match"].values
    positions = dm["position"].values
    length = len(matches)

    dx, ds = [], []
    nmms = 0
    segflag = fflag = False
    stpos = pos = fstpos = fpos = nsnps = fsnps = mmpos = 0

    def get_dcm(start, end):
        """
        Interpolates cM distance between two genomic positions.

        np.interp clamps out-of-range input to the boundary value, so an
        interval lying entirely outside the map would collapse to exactly
        0.0 cM. That is a fabricated measurement, not a zero-length segment;
        NaN is returned instead so no meaningless length can reach an output
        table. Downstream behaviour is unchanged - NaN fails the `> cutoff`
        test exactly as 0.0 did.
        """
        if len(dmap_positions) == 0:
            return float('nan')
        map_lo, map_hi = dmap_positions[0], dmap_positions[-1]
        if (start < map_lo and end < map_lo) or (start > map_hi and end > map_hi):
            return float('nan')
        stcm = np.interp(start, dmap_positions, dmap_cms)
        fincm = np.interp(end, dmap_positions, dmap_cms)
        return fincm - stcm

    # Iterative scan through the DNA sequence to find segments
    for i in range(length):
        m, p = matches[i], positions[i]
        if not segflag:
            if m in ('yellow', 'limegreen'):
                nsnps, segflag, stpos = 1, True, p
                if m == 'limegreen':
                    fsnps, fstpos, fflag = 1, p, True
        else:
            if m in ('yellow', 'limegreen'):
                nsnps += 1
                pos = p
                if fflag:
                    if m == 'limegreen':
                        fsnps, fpos = fsnps + 1, p
                    else:
                        fflag = False
                        if fsnps > fir_snp_min:
                            dcm = get_dcm(fstpos, fpos)
                            if dcm > fir_cutoff:
                                ds.append({"Chr": chrom, "Start Mb": fstpos, "Finish Mb": fpos, "No. SNPs": fsnps, "Length (cM)": round(dcm, 1)})
                        fsnps = 0
                else:
                    if m == 'limegreen':
                        fsnps, fstpos, fflag = 1, p, True
            else: # m == 'crimson' (No match)
                if fflag:
                    if fsnps > fir_snp_min:
                        dcm = get_dcm(fstpos, fpos)
                        if dcm > fir_cutoff:
                            ds.append({"Chr": chrom, "Start Mb": fstpos, "Finish Mb": fpos, "No. SNPs": fsnps, "Length (cM)": round(dcm, 1)})
                    fflag, fsnps = False, 0

                nmms += 1
                if nmms == 1:
                    mmpos = p
                else:
                    # End segment if mismatches are too close
                    if p - mmpos < mm_dist * 1000:
                        segflag, nmms = False, 0
                        if nsnps > hir_snp_min:
                            dcm = get_dcm(stpos, pos)
                            if dcm > hir_cutoff:
                                dx.append({"Chr": chrom, "Start Mb": stpos, "Finish Mb": pos, "No. SNPs": nsnps, "Length (cM)": round(dcm, 1)})
                        nsnps = 0
                    else:
                        nmms, mmpos = 1, p

    # Capture any segments remaining at the end of the chromosome
    if segflag and nsnps > hir_snp_min:
        dcm = get_dcm(stpos, pos)
        if dcm > hir_cutoff:
            dx.append({"Chr": chrom, "Start Mb": stpos, "Finish Mb": pos, "No. SNPs": nsnps, "Length (cM)": round(dcm, 1)})
    if fflag and fsnps > fir_snp_min:
        dcm = get_dcm(fstpos, fpos)
        if dcm > fir_cutoff:
            ds.append({"Chr": chrom, "Start Mb": fstpos, "Finish Mb": fpos, "No. SNPs": fsnps, "Length (cM)": round(dcm, 1)})

    return pd.DataFrame(dx), pd.DataFrame(ds)

def repair_files_optimized(dm, fir_snp_min, mm_dist, unknown_snps='legacy'):
    """
    Noise reduction: smooths over isolated mismatches or small segments.
    - Fills small gaps in limegreen segments.
    - Reassigns isolated crimson SNPs to yellow.
    """
    if unknown_snps == 'improved':
        known = dm['match'] != 'grey'
        repaired = repair_files_optimized(dm.loc[known].copy(), fir_snp_min, mm_dist)
        dm = dm.copy()
        dm.loc[known, 'match'] = repaired['match'].to_numpy()
        return dm
    matches, positions = dm['match'].values, dm['position'].values
    length = len(matches)
    firs = fir_snp_min // 2
    is_limegreen = matches == 'limegreen'
    new_matches = matches.copy()

    # Smooth limegreen gaps
    for i in range(firs + 1, length - firs - 1):
        if matches[i] in ('crimson', 'yellow'):
            if np.all(is_limegreen[i-firs : i]) and np.all(is_limegreen[i+1 : i+firs]):
                new_matches[i] = 'limegreen'

    # Identify and reassign isolated crimson SNPs
    crimson_idx = np.where(new_matches == 'crimson')[0]
    if len(crimson_idx) > 0:
        mm_dst = mm_dist * 1000
        for i in range(len(crimson_idx)):
            curr_pos = positions[crimson_idx[i]]
            isolated = True
            if i > 0 and curr_pos - positions[crimson_idx[i-1]] <= mm_dst:
                isolated = False
            if i < len(crimson_idx) - 1 and positions[crimson_idx[i+1]] - curr_pos <= mm_dst:
                isolated = False
            if isolated:
                new_matches[crimson_idx[i]] = 'yellow'

    dm['match'] = new_matches
    return dm

def get_dplot_optimized(q, dtot, dxtot, dstot, pair_name, chrom_true_size, resolution, linear_chromosome, chr_len, siblings):
    """
    Prepares the data for graphical representation (plotting).
    Bins the genetic data into 'pixels' for the output image.
    Determines recombination points by tracking changes in segment types.
    """
    res_val = min(resolution * 1000, len(dtot))
    if chrom_true_size:
        length = dtot['position'].iloc[-1] - dtot['position'].iloc[0]
        div = (len(dtot) * 250000000) // (res_val * length)
    else:
        div = len(dtot) // res_val
    div = max(1, div)

    matches, positions = dtot[pair_name].values, dtot['position'].values
    num_bins = len(dtot) // div + 1
    dplot_matches, dplot_positions = np.full(num_bins, 'grey', dtype=object), np.zeros(num_bins)

    # Binning logic: majority/priority voting for bin color
    for b in range(num_bins):
        start, end = b * div, min((b + 1) * div, len(dtot))
        if start >= end:
            break
        counts = Counter(matches[start:end])
        if counts['crimson'] > 0:
            dplot_matches[b] = 'crimson'
        elif counts['yellow'] > counts['grey']:
            dplot_matches[b] = 'yellow'
        elif counts['limegreen'] > counts['grey']:
            dplot_matches[b] = 'limegreen'
        dplot_positions[b] = positions[end-1]

    dplot = pd.DataFrame({'match': dplot_matches, 'position': dplot_positions, 'bar': 'black'})
    # Map HIR (blue) and FIR (orange) segments onto the plot
    for df_tot, color in [(dxtot, 'blue'), (dstot, 'orange')]:
        if len(df_tot) > 0:
            relevant = df_tot[df_tot['pair'] == pair_name]
            for _, row in relevant.iterrows():
                dplot.loc[(dplot['position'] >= row['Start Mb']) & (dplot['position'] <= row['Finish Mb']), 'bar'] = color

    rps, rnames = [], []
    p1, p2 = pair_name.split('-')
    # Track segment changes as potential recombination points (RPs)
    if p1 in siblings and p2 in siblings:
        bars = dplot['bar'].to_numpy()
        bar_changes = np.where(bars[1:] != bars[:-1])[0] + 1
        for idx in bar_changes:
            rps.append(idx)
            rnames.append(pair_name)

    return dplot, rps, rnames

def select_rp_boundaries(all_rps, all_rnames, plot_positions, chr_len, tolerance_kb,
                         assign, siblings, transition_types=None):
    """Center NIR/HIR groups; anchor grouped FIR evidence at a detected FIR edge."""
    tolerance = max(0, tolerance_kb * 1000)
    types = transition_types if transition_types is not None else ['nir_hir']*len(all_rps)
    candidates = [(int(plot_positions[index]), name, kind)
                  for index, name, kind in zip(all_rps, all_rnames, types)
                  if 0 <= index < len(plot_positions) and 0 < plot_positions[index] < chr_len]
    definite = sorted({bp for bp, _, kind in candidates if kind == 'fir'})
    # Different pairings can detect the same sibling's FIR switch at slightly
    # different coordinates. Group those edges, retaining the first FIR point.
    # Never merge two distinct edges from the same pair (e.g. a short FIR block).
    fir_groups: list[tuple[int, set[str], set[str]]] = []
    for bp in definite:
        pairs = {name for point, name, kind in candidates if point == bp and kind == 'fir'}
        common = set.intersection(*(set(name.split('-')) for name in pairs))
        fir_group = next((item for item in reversed(fir_groups)
                          if bp-item[0] < max(1, tolerance)
                          and not (pairs & item[1]) and common & item[2]), None)
        if fir_group is None:
            fir_groups.append((bp, pairs, common))
        else:
            fir_group[1].update(pairs)
            fir_group[2].intersection_update(common)
    anchors = {bp: bp for bp, _, _ in fir_groups}
    approximate = sorted({bp for bp, _, kind in candidates if kind != 'fir'
                          and bp >= tolerance
                          and not any(abs(bp-fixed) < max(1, tolerance) for fixed in definite)})
    group = []
    for bp in approximate:
        if group and bp-group[0] >= max(1, tolerance):
            anchors[(group[0]+group[-1]+1)//2] = group[0]
            group = []
        group.append(bp)
    if group:
        anchors[(group[0]+group[-1]+1)//2] = group[0]
    vote_anchors = {}
    previous = 0
    for bp in sorted({bp for bp, _, _ in candidates}):
        if bp-previous >= tolerance:
            previous = bp
        vote_anchors[bp] = previous or bp
    labels = {}
    for bp, anchor in sorted(anchors.items()):
        # Keep the upstream voting window at the original group anchor, so
        # centering a column alone does not change its sibling assignment.
        anchor = vote_anchors[anchor]
        votes = [kit for other, name, _ in candidates if abs(other-anchor) < max(1, tolerance)
                 for kit in name.split('-')]
        if votes and assign and len(siblings) > 2:
            labels[bp] = Counter(votes).most_common(1)[0][0]
    return sorted(anchors), labels


def pair_visual_coverage(dna1, dna2, merged, chrom):
    """Keep raw pair coverage separate from legacy matching and repaired states."""
    merged = merged.loc[merged['chromosome'] == chrom]
    invalid = [bp for dna in (dna1, dna2)
               for chromosome, bp in dna.attrs.get('missing_coverage', []) if chromosome == chrom]
    # Kit-specific SNPs are not failed comparisons: different array designs
    # routinely interleave them with shared markers. Only explicit no-calls
    # and long gaps between actual pair observations mask the segment band.
    positions = np.unique(np.concatenate([
        merged['position'].to_numpy(),
        np.asarray(invalid, dtype=np.int64)]))
    alleles = merged.loc[:, ['allele1_1', 'allele2_1', 'allele1_2', 'allele2_2']]
    called = alleles.isin(['A', 'C', 'G', 'T']).all(axis=1)
    observed = np.isin(positions, merged.loc[called, 'position'].to_numpy())
    observed &= ~np.isin(positions, invalid)
    return positions, observed


def thread_chromosome(chrom, match_pairs, individuals, files_path, map_positions, map_cms, chr_len, siblings, config_params):
    """
    Main worker function for analyzing a single chromosome.
    Orchestrates DNA loading, matching, smoothing, and image preparation.
    Executed in parallel for each chromosome.
    """

    # Verify chromosome exists in all sibling DNA files
    for sib in siblings:
        sib_dna = worker_dna_cache.get(sib)
        if sib_dna is None or not (sib_dna['chromosome'] == chrom).any():
            print(f"\nChromosome {chrom} is missing from sibling DNA file ({sib}), skipping.\n", flush=True)
            return None

    # Verify chromosome exists in all cousin DNA files if running in cousins mode
    cousins_list = config_params.get('COUSINS', [])
    if cousins_list:
        for cou in cousins_list:
            cou_dna = worker_dna_cache.get(cou)
            if cou_dna is None or not (cou_dna['chromosome'] == chrom).any():
                print(f"\nChromosome {chrom} is missing from cousin DNA file ({cou}), skipping.\n", flush=True)
                return None

    print(f"Analyzing chromosome{chrom}...", flush=True)

    # Genetic analysis begins (DNA data is already cached in main thread)
    hir_cutoff = config_params['X_HIR_CUTOFF'] if chrom == 23 else config_params['HIR_CUTOFF']
    fir_cutoff = config_params['X_FIR_CUTOFF'] if chrom == 23 else config_params['FIR_CUTOFF']
    unknown_snps = config_params.get('UNKNOWN_SNPS', 'legacy')

    dtot_parts, tables_data, tracks = [], [], []
    dxtot, dstot = pd.DataFrame(), pd.DataFrame()

    # Step 2: Genetic Analysis (CPU-bound)
    for pair in match_pairs:
        pair_name = f"{pair[0]}-{pair[1]}"
        dna1, dna2 = worker_dna_cache.get(pair[0]), worker_dna_cache.get(pair[1])
        if dna1 is None or dna2 is None:
            continue

        # Merge individual DNA data on common genetic markers
        dm = pd.merge(dna1[dna1['chromosome'] == chrom], dna2[dna2['chromosome'] == chrom],
                      on=("rsid", "chromosome", "position"), suffixes=('_1', '_2'))
        if len(dm) == 0:
            continue

        coverage = pair_visual_coverage(dna1, dna2, dm, chrom)

        # Vectorized matching and optional repair
        dm["match"] = apply_conditions_vectorized(dm["allele1_1"].values, dm["allele2_1"].values,
                                                 dm["allele1_2"].values, dm["allele2_2"].values,
                                                 config_params['NO_CALL'], unknown_snps)

        if config_params['REPAIR_FILES']:
            dm = repair_files_optimized(dm, config_params['FIR_SNP_MIN'], config_params['MM_DIST'], unknown_snps)

        # Extract HIR and FIR segments
        dx, ds = scan_genomes_optimized(dm, chrom, hir_cutoff, fir_cutoff, config_params['HIR_SNP_MIN'],
                                       config_params['FIR_SNP_MIN'], config_params['MM_DIST'],
                                       map_positions, map_cms, unknown_snps)

        tables_data.append((pair_name, dx, ds))
        ordered = dm.sort_values('position')
        tracks.append((pair_name, ordered['position'].to_numpy(), ordered['match'].to_numpy(), dx, ds, coverage))
        dx['pair'], ds['pair'] = pair_name, pair_name
        dxtot = pd.concat([dxtot, dx], ignore_index=True)
        dstot = pd.concat([dstot, ds], ignore_index=True)
        dtot_parts.append(dm.loc[:, ['position', 'match']].rename(columns={'match': pair_name}))

    if not dtot_parts:
        return None

    # Combine all pair matches into a single chromosome master table
    dtot = dtot_parts[0]
    for part in dtot_parts[1:]:
        dtot = pd.merge(dtot, part, on='position', how='outer' if not config_params['MERGE_FILES'] else 'inner')
    dtot = dtot.fillna('grey').sort_values('position').reset_index(drop=True)

    # Preserve upstream RP detection; draw independently in genomic coordinates.
    all_rps, all_rnames, all_rtypes, pair_images = [], [], [], []
    rp_pair_plots, rp_decisions, mismatch_reviews = [], [], []
    joint_interval_audit = None
    chromosome_inference = None
    rp_label_decisions = None
    rendered_inheritance_audit = None
    wdir = config_params['WORKING_DIRECTORY'] + "/"
    plot_positions = np.array([])
    for q, (pair_name, _, _, _, _, _) in enumerate(tracks):
        dplot, rps, rnames = get_dplot_optimized(q, dtot, dxtot, dstot, pair_name,
            config_params['CHROM_TRUE_SIZE'], config_params['RESOLUTION'], False, chr_len, siblings)
        all_rps.extend(rps)
        all_rnames.extend(rnames)
        bars = dplot['bar'].to_numpy()
        all_rtypes.extend('fir' if 'orange' in (bars[index-1], bars[index]) else 'nir_hir'
                          for index in rps)
        plot_positions = dplot['position'].to_numpy()
        if config_params.get('RP_SET_RULES', 'legacy') == 'improved':
            rp_pair_plots.append((pair_name, dplot))
    last_dplot_len = len(plot_positions)
    layout = config_params.get('SAVED_LAYOUTS', {}).get('Chr%s' % chrom)
    labels = {}
    if layout is None:
        selected = []
        if config_params['AUTO_REC_PNTS']:
            if config_params.get('RP_SET_RULES', 'legacy') == 'improved' and chrom != 23 and not cousins_list:
                from vp_rp_evidence import genomic_pair_evidence
                from vp_recombination import select_improved_rp_boundaries
                rp_pair_plots, mismatch_reviews = genomic_pair_evidence(
                    tracks, chr_len, config_params['MM_DIST'], config_params['ARP_TOLERANCE'])
                selected, labels, rp_decisions = select_improved_rp_boundaries(
                    rp_pair_plots, chr_len, config_params['ARP_TOLERANCE'],
                    config_params['AUTO_RP_ASSIGN'], siblings, chrom,
                    segment_tables=tables_data, fir_snp_min=config_params['FIR_SNP_MIN'],
                    ignore_coverage_transitions=True)
                from vp_rp_quality import review_joint_excursions, audit_joint_intervals
                from vp_recombination import displayed_assignments
                rp_decisions = review_joint_excursions(rp_decisions, mismatch_reviews,
                    tables_data, siblings, config_params['ARP_TOLERANCE'],
                    config_params['HIR_SNP_MIN'], fir_cutoff, map_positions, map_cms)
                retained = [item for item in rp_decisions if item['status'] == 'retained']
                selected = sorted({item['position_bp'] for item in retained})
                labels = displayed_assignments(retained, config_params['AUTO_RP_ASSIGN'])
                joint_interval_audit = audit_joint_intervals(rp_pair_plots, siblings)
                for decision in rp_decisions:
                    decision['evidence_revision'] = '1.3.3_genomic_intervals'
                    nearby = [item for item in mismatch_reviews
                              if item['start_bp'] <= decision['position_bp'] <= item['end_bp']
                              or any(item['start_bp'] <= transition['position_bp'] <= item['end_bp']
                                     for transition in decision['evidence'])]
                    decision['mismatch_interval_evidence'] = nearby
                retained = [item for item in rp_decisions if item['status'] == 'retained']
                unresolved = sum(bool(item['unresolved']) for item in retained)
                dismissed = len(rp_decisions)-len(retained)
                print(f'[VP_RP] Chr{chrom}: {len(selected)} local RP candidates; {dismissed} suspect candidates dismissed; {unresolved} candidates with uncertainty (see RP decisions JSON)', flush=True)
                print(f"[VP_RP_AUDIT] Chr{chrom}: {joint_interval_audit['intervals_checked']} joint intervals checked; {joint_interval_audit['inconsistent_intervals']} conflicting observed intervals", flush=True)
                # Local rules propose candidates; the shared global pass chooses
                # the final RP positions and sibling assignments.
                from vp_rp_pipeline import chromosome_genotypes, infer_rp_path, inferred_rp_labels
                raw_genotypes, duplicate_loci = chromosome_genotypes(worker_dna_cache, siblings, chrom)
                from vp_rp_priors import transition_prior_from_config
                chromosome_inference = infer_rp_path(joint_interval_audit['intervals'],
                    rp_decisions, siblings, raw_genotypes, map_positions, map_cms,
                    config_params['FIR_SNP_MIN'], fir_cutoff, config_params['MM_DIST'],
                    chromosome=chrom, transition_prior=transition_prior_from_config(config_params))
                chromosome_inference['masked_duplicate_loci'] = duplicate_loci
                selected = sorted({event['position_bp'] for event in chromosome_inference['events']})
                labels, rp_label_decisions = inferred_rp_labels(chromosome_inference,
                    config_params['AUTO_RP_ASSIGN'])
                print(f"[VP_RP_INFERENCE] Chr{chrom}: {len(selected)} final RPs; "
                      f"{chromosome_inference['search']} chromosome-wide search; "
                      f"{chromosome_inference['transition_prior_model']['mode']} transition costs; "
                      f"{len(chromosome_inference['uncertain_transition_reviews'])} midpoint reviews; "
                      f"{sum(not r['hard_anchor'] for r in chromosome_inference['fir_evidence_reviews'])} sparse repair-dependent FIR reviews", flush=True)
            else:
                selected, labels = select_rp_boundaries(all_rps, all_rnames, plot_positions,
                    chr_len, config_params['ARP_TOLERANCE'], config_params['AUTO_RP_ASSIGN'], siblings, all_rtypes)
                if config_params.get('RP_SET_RULES', 'legacy') == 'improved':
                    rp_decisions = [{'rule': 'legacy_X_fallback', 'reason': 'Autosomal improved rules do not apply to X'}]
        width = 1000 * config_params['RESOLUTION']
        graphic_start = first_covered_position(tracks)
        # Preserve any earlier selected boundary rather than dropping RP evidence.
        if selected:
            graphic_start = min(graphic_start, max(0, min(selected)-1))
        if config_params['CHROM_TRUE_SIZE']:
            factor = ((float(np.interp(chr_len, map_positions, map_cms))
                       - float(np.interp(graphic_start, map_positions, map_cms)))/config_params['REFERENCE_CM']
                      if display_mode(config_params['LINEAR_CHROMOSOME']) == 'cm' else (chr_len-graphic_start)/249250621)
            width *= factor
        layout = make_layout(chr_len, selected, width, config_params['LINEAR_CHROMOSOME'],
                             map_positions, map_cms, siblings, start=graphic_start,
                             marker_positions=dtot['position'].to_numpy())
    generated = []
    inferred_images = {}
    for pair_name, positions, states, hir, fir, coverage in tracks:
        path = f'{wdir}{pair_name} {chrom}.png'
        chromosome_image(positions, states, hir, fir, layout, path, coverage=coverage)
        if chromosome_inference is not None:
            from PIL import Image
            from vp_graphics import render_inferred_band
            with Image.open(path) as image:
                pixels = np.array(image)
            pixels = render_inferred_band(pixels, layout, chromosome_inference['intervals'], pair_name)
            Image.fromarray(pixels).save(path)
            with Image.open(path) as saved:
                inferred_images[pair_name] = np.array(saved)
        generated.append(path)
        pair_images.append((pair_name, layout['pixels'][-1]))
    if chromosome_inference is not None:
        from vp_graphics import audit_rendered_inheritance
        rendered_inheritance_audit = audit_rendered_inheritance(inferred_images, layout)
        if rendered_inheritance_audit['inconsistent_pixels']:
            raise ValueError(f'Refusing inconsistent inferred graphics on Chr{chrom}')
    if config_params['SCALE_ON'] and not cousins_list:
        path = f'{wdir}scale {chrom}.png'
        scale_image(layout, path)
        generated.append(path)

    return {
        'chrom': chrom, 'tables': tables_data, 'pair_images': pair_images,
        'arp_info': (all_rps, all_rnames, last_dplot_len),
        'layout': layout, 'rp_labels': labels, 'generated_images': generated,
        'rp_decisions': rp_decisions,
        'mismatch_interval_reviews': mismatch_reviews,
        'joint_interval_audit': joint_interval_audit,
        'chromosome_inference': chromosome_inference,
        'rp_label_decisions': rp_label_decisions,
        'rendered_inheritance_audit': rendered_inheritance_audit,
        'dxtot_pairs': list(dxtot['pair'].unique()) if len(dxtot) > 0 else []
    }




def find_next_line(ws, col, addn):
    """Helper to find the next empty row in a given Excel column."""
    lr = 0
    for i in range(ws.max_row, 0, -1):
        if ws.cell(i, col).value is not None:
            lr = i
            break
    return lr + addn

def paste_tables(ws, dx, ds, pair_name, fir_tables, show_no_matches):
    """Pastes segment data (Start, End, SNPs, cM) into the Excel worksheet."""
    side, align = Side(border_style="thin"), Alignment(horizontal="center")
    border = Border(left=side, right=side, top=side, bottom=side)
    if not show_no_matches and len(dx) == 0:
        return

    def _paste(data, title):
        data.drop('pair', axis=1, inplace=True)
        line = find_next_line(ws, 2, 2)
        if len(data) > 0:
            ws.cell(line, 2).value = title
        for i, col in enumerate(data.columns):
            c = ws.cell(line + 1, 2 + i)
            c.value, c.alignment, c.border = col, align, border
        for i in range(len(data)):
            for j in range(5):
                c = ws.cell(line + 2 + i, 2 + j)
                c.value, c.alignment, c.border = data.iloc[i, j], align, border

    _paste(dx, pair_name)
    if fir_tables and len(ds) > 0:
        _paste(ds, f"{pair_name} FIR Table")


def format_sheet(ws):
    """Sets standard column widths and freezes panes for readability."""
    ws.column_dimensions["A"].width = 1
    for char, w in zip("BCDEFG", [5, 11, 12, 11, 13, 14]):
        ws.column_dimensions[char].width = w

def add_borders(ws, col):
    """Draws vertical borders to demarcate the chromosome visualization area."""
    next_line = find_next_line(ws, 7, 3)
    side = Side(border_style="thick")
    border = Border(left=side)
    for i in range(1, next_line):
        for j in range(8, col + 1):
            ws.cell(i, j).border = border

def add_chroms(ws, col, siblings, auto_rec_pnts):
    """Adds labels and colored background block markers for each sibling."""
    next_line = find_next_line(ws, 7, -len(siblings) * 3 + 1 if auto_rec_pnts else 3)
    for w, name in enumerate(siblings):
        ws.cell(next_line + w * 3, 7).value = name
        ws.cell(next_line + w * 3, 7).alignment = Alignment(horizontal="center")
        for i in range(8, col):
            # Magenta and Neon Green background indicators
            ws.cell(next_line + w * 3, i).fill = PatternFill("solid", fgColor="FF00FF")
            ws.cell(next_line + 1 + w * 3, i).fill = PatternFill("solid", fgColor="98FF00")

    # Legend color markers
    fills = [("FF00FF", 3), ("98FF00", 4), ("00FFFF", 6), ("FFCC00", 7), ("FF00FF", 9), ("FFCC00", 10), ("00FFFF", 12), ("98FF00", 13)]
    for color, row in fills:
        ws.cell(row, col + 1).fill = PatternFill("solid", fgColor=color)

def delete_images(paths):
    """Remove only this run's generated images, preserving unrelated PNGs."""
    for path in paths:
        if os.path.exists(path):
            os.remove(path)

def ensure_visible_worksheet(wb):
    """Guarantee openpyxl can save by keeping at least one visible worksheet."""
    if not wb.worksheets:
        ws = wb.create_sheet("Results")
        ws["A1"] = "No chromosome sheets were generated."
        ws["A2"] = "Check input files and filters in VP_configV1.py."
        return

    visible_sheets = [ws for ws in wb.worksheets if ws.sheet_state == "visible"]
    if not visible_sheets:
        wb.worksheets[0].sheet_state = "visible"

def export_segments(segments, working_directory, excel_file_name, run_parameters):
    """
    Writes the segment tables as CSV and JSON next to the .xlsx.

    The workbook is good for reading; it is poor for feeding anything else.
    These files let segment data reach the tools genealogists actually use -
    DNA Painter, spreadsheets, GEDmatch-style comparison - without retyping.

    Three files are produced:
      <name>_segments.csv     every segment, long format, one row per segment
      <name>_dnapainter.csv   DNA Painter import layout (Chr/Start/End/cM/SNPs/Match)
      <name>_segments.json    the same data plus the parameters of the run

    The JSON carries the run parameters because a segment list is not
    interpretable without them: HIR_CUTOFF and FIR_CUTOFF alone determine what
    was reported and what was discarded.

    `segments` is a list of (chromosome, pair_name, hir_frame, fir_frame).
    """
    import json

    rows = []
    for chrom, pair_name, hir, fir in segments:
        for kind, frame in (("HIR", hir), ("FIR", fir)):
            if frame is None or len(frame) == 0:
                continue
            for _, seg in frame.iterrows():
                rows.append({
                    "Pair": pair_name,
                    "Type": kind,
                    "Chr": int(seg["Chr"]),
                    "Start": int(seg["Start Mb"]),
                    "End": int(seg["Finish Mb"]),
                    "SNPs": int(seg["No. SNPs"]),
                    "cM": float(seg["Length (cM)"]),
                })

    if not rows:
        print("[VP_EXPORT] No segments to export.", flush=True)
        return []

    table = pd.DataFrame(rows).sort_values(["Pair", "Type", "Chr", "Start"]).reset_index(drop=True)
    base = os.path.join(working_directory, excel_file_name)
    written = []

    csv_path = f"{base}_segments.csv"
    table.to_csv(csv_path, index=False)
    written.append(csv_path)

    # DNA Painter expects Chr/Start/End required, cM/SNPs/Match optional. Only
    # HIR is exported: DNA Painter paints DNA shared with a match, and an FIR
    # region is a property of a sibling pair rather than a segment to paint.
    painter = table.loc[table["Type"] == "HIR", ["Chr", "Start", "End", "cM", "SNPs", "Pair"]].copy()
    painter.columns = ["Chr", "Start Position", "End Position", "cM", "SNPs", "Match"]
    painter_path = f"{base}_dnapainter.csv"
    painter.to_csv(painter_path, index=False)
    written.append(painter_path)

    json_path = f"{base}_segments.json"
    with open(json_path, "w") as handle:
        json.dump(
            {
                "parameters": run_parameters,
                "segment_count": {"HIR": int((table["Type"] == "HIR").sum()),
                                  "FIR": int((table["Type"] == "FIR").sum())},
                "segments": table.to_dict(orient="records"),
            },
            handle,
            indent=2,
        )
    written.append(json_path)

    print(f"[VP_EXPORT] {len(table)} segments -> {os.path.basename(csv_path)}, "
          f"{os.path.basename(painter_path)}, {os.path.basename(json_path)}", flush=True)
    return written

if __name__ == "__main__":
    start_time = time.time()
    try:
        requested_mode = display_mode(LINEAR_CHROMOSOME)
    except ValueError as error:
        print('[VP_CONFIG_ERROR] '+str(error), flush=True)
        sys.exit(2)
    print('Visual Phaser V1.3.3 — experimental evidence revision', flush=True)
    if RP_SET_RULES == 'improved':
        print('[VP_RP] Algorithm: chromosome-wide inheritance inference with midpoint and FIR quality reviews.', flush=True)
        print('[VP_RP] Experimental: curated-reference acceptance still has unresolved failures; review RP diagnostics.', flush=True)
    print(f"UNKNOWN_SNPS = {UNKNOWN_SNPS}", flush=True)
    print(f"RP_SET_RULES = {RP_SET_RULES}", flush=True)
    if RP_SET_RULES == 'improved' and AUTO_REC_PNTS and not COUSINS and (len(SIBLINGS) < 3 or len(set(SIBLINGS)) != len(SIBLINGS)):
        print('[VP_CONFIG_ERROR] Improved RP rules require at least three distinct full siblings. Select legacy for two siblings.', flush=True)
        sys.exit(2)
    from vp_rp_priors import transition_prior_from_config
    try:
        transition_prior = transition_prior_from_config(_cfg)
        if RP_SET_RULES == 'improved' and AUTO_REC_PNTS and not COUSINS and (
                not CHROMOSOMES or any(int(c) in range(1, 23) for c in CHROMOSOMES)):
            transition_prior.load()
            print(f'[VP_RP] Transition mode: {transition_prior.mode}', flush=True)
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        print('[VP_CONFIG_ERROR] '+str(error), flush=True)
        sys.exit(2)
    FILES_PATH, WORKING_DIRECTORY, MAP_PATH = map(os.path.normpath, [FILES_PATH, WORKING_DIRECTORY, MAP_PATH])
    wdir = WORKING_DIRECTORY + "/"

    # Load or create the Excel workbook
    xlname = os.path.join(wdir, f"{EXCEL_FILE_NAME}.xlsx")
    saved_layouts, last_rows, graphic_rows = read_cousin_layouts(xlname) if COUSINS else ({}, {}, {})
    if COUSINS:
        if any(layout['mode'] != requested_mode for layout in saved_layouts.values()):
            saved_modes = {layout['mode'] for layout in saved_layouts.values()}
            names = {'cm': 'cM', 'bp': 'base-pair', 'lmo': 'legacy marker order'}
            message = [
                'Cousin comparisons cannot be added because the chromosome scales differ.',
                'Reference workbook: '+os.path.normpath(xlname),
                'Saved scale: '+', '.join(names[mode] for mode in sorted(saved_modes))+'.',
                'Selected scale: '+names[requested_mode]+' (LINEAR_CHROMOSOME = '+str(LINEAR_CHROMOSOME)+').',
            ]
            if len(saved_modes) == 1:
                required = {'cm': 'True', 'bp': 'False', 'lmo': "'lmo'"}[next(iter(saved_modes))]
                message.append('Set LINEAR_CHROMOSOME = '+required+' in the configuration, save it, and run again.')
            else:
                message.append('This reference contains mixed scales. Use separate reference workbooks for each scale.')
            message.append('To use a different scale, create a new sibling reference with a new output filename. The existing workbook has not been changed.')
            for line in message:
                print('[VP_CONFIG_ERROR] '+line, flush=True)
            sys.exit(2)
    if not COUSINS and os.path.exists(xlname):
        if not confirm_reference_overwrite(xlname):
            print('[VP_RUN_ABORTED] Run aborted. The existing workbook has not been changed.', flush=True)
            sys.exit(0)
    wb = Workbook()
    del wb['Sheet']

    # Pre-flight check: ensure all requested individuals have DNA files
    if not COUSINS:
        individuals = list(set(SIBLINGS) | set(PHASED_FILES) | set(EVIL_TWINS) | set(COUSINS))
    else:
        SIBLINGS = next(iter(saved_layouts.values()))['siblings']
        individuals = list(set(SIBLINGS) | set(COUSINS))
    missing_individuals = [ind for ind in individuals if isinstance(ind, str) and not any(ind + "_raw" in f for f in os.listdir(FILES_PATH))]
    if missing_individuals:
        print("\n[VP_INPUT_ERROR] DNA file(s) not found.", flush=True)
        print(f"[VP_INPUT_ERROR] Missing individuals: {', '.join(missing_individuals)}.", flush=True)
        print("[VP_INPUT_ERROR] Expected filename pattern includes '<name>_raw'.", flush=True)
        sys.exit(2)

    # Pre-flight check: ensure every configured individual loads into a usable DataFrame.
    print(f"Loading DNA for {len(individuals)} individuals...", flush=True)
    if not individuals:
        print("\n[VP_INPUT_ERROR] No individuals are configured to process.", flush=True)
        print("[VP_INPUT_ERROR] Add one or more names to SIBLINGS (or relevant lists) in VP_configV1.py.", flush=True)
        sys.exit(2)

    load_failures = []
    with ThreadPoolExecutor(max_workers=min(len(individuals), 8)) as executor:
        futures = {executor.submit(agnostic_load_individual_dna, ind, FILES_PATH, NO_CALL, True): ind for ind in individuals}
        for future in as_completed(futures):
            ind, ind_df, error_text = future.result()
            if ind_df is None or ind_df.empty:
                load_failures.append((ind, error_text or "Unknown parsing error."))
            else:
                with cache_lock:
                    worker_dna_cache[ind] = ind_df

    if load_failures:
        print("\n[VP_INPUT_ERROR] One or more individuals could not be loaded into usable DNA data.", flush=True)
        print("[VP_INPUT_ERROR] Check FILES_PATH and input file format (columns/delimiter/content).", flush=True)
        for ind, reason in load_failures:
            print(f"[VP_INPUT_ERROR] {ind}: {reason}", flush=True)
        sys.exit(2)

    # Coordinate-system validation. Everything below assumes GRCh37/hg19, and a
    # build mismatch is otherwise silent: the pair merge keys on 'position', so
    # files on different builds join on almost nothing and the run reports that
    # the individuals share no DNA.
    coordinate_problems = check_coordinate_consistency(worker_dna_cache)
    if coordinate_problems:
        print("\n[VP_INPUT_ERROR] The DNA files are not on a common genomic coordinate system.", flush=True)
        for problem in coordinate_problems:
            print(f"[VP_INPUT_ERROR] {problem}", flush=True)
        sys.exit(2)

    # Load genetic map (Distance vs genomic position)
    dmap_source = pd.read_csv(os.path.join(MAP_PATH, "min_map.txt"), sep="\t", header=0)
    # Standard chromosome lengths for GRCh37/hg19
    chr_lens = [249250621, 243199373, 198022430, 191154276, 180915260, 171115067, 159138663, 146364022, 141213431, 135534747, 135006516, 133851895, 115169878, 107349540, 102531392, 90354753, 81195210, 78077248, 59128983, 63025520, 48129895, 51304566, 155270560]

    # Setup comparison pairs based on config
    if COUSINS:
        match_pairs = [(s, c) for s in SIBLINGS for c in COUSINS if s != c]
        CHROMOSOMES = CHROMOSOMES or [int(c[3:]) for c in saved_layouts]
    else:
        # Generate combinations for Sibling pairs and Phased files
        match_pairs = list(combinations(SIBLINGS, 2)) + list(combinations(PHASED_FILES, 2))
        for sib in SIBLINGS:
            for etw in EVIL_TWINS:
                if sib not in etw:
                    match_pairs.append((sib, etw))

    config_params = {
        'HIR_CUTOFF': HIR_CUTOFF, 'FIR_CUTOFF': FIR_CUTOFF, 'X_HIR_CUTOFF': X_HIR_CUTOFF, 'X_FIR_CUTOFF': X_FIR_CUTOFF,
        'HIR_SNP_MIN': HIR_SNP_MIN, 'FIR_SNP_MIN': FIR_SNP_MIN, 'MM_DIST': MM_DIST, 'NO_CALL': NO_CALL,
        'UNKNOWN_SNPS': UNKNOWN_SNPS,
        'RP_SET_RULES': RP_SET_RULES,
        'RP_TRANSITION_MODE': transition_prior.mode,
        'RP_BHERER_MAP_PATH': transition_prior.archive_path,
        'RP_MAP_REFERENCE_CM': transition_prior.reference_cm,
        'RP_MAP_MIN_CM': transition_prior.minimum_cm,
        'RP_MAP_STRENGTH': transition_prior.strength,
        'REPAIR_FILES': REPAIR_FILES, 'MERGE_FILES': MERGE_FILES, 'RESOLUTION': RESOLUTION, 'SCALE_ON': SCALE_ON,
        'CHROM_TRUE_SIZE': CHROM_TRUE_SIZE, 'LINEAR_CHROMOSOME': LINEAR_CHROMOSOME, 'WORKING_DIRECTORY': WORKING_DIRECTORY,
        'AUTO_REC_PNTS': AUTO_REC_PNTS, 'AUTO_RP_ASSIGN': AUTO_RP_ASSIGN, 'ARP_TOLERANCE': ARP_TOLERANCE,
        'COUSINS': COUSINS, 'SAVED_LAYOUTS': saved_layouts,
        'REFERENCE_CM': float(dmap_source.loc[dmap_source['Chromosome'] == 1, 'cM'].max()
                              - dmap_source.loc[dmap_source['Chromosome'] == 1, 'cM'].min())
    }

    chrom_list = [int(c) for c in CHROMOSOMES] if CHROMOSOMES else list(range(1, 24))
    print(f"\nProcessing {len(chrom_list)} chromosomes using Threads and Multiprocessing...\nThis will take a few seconds. Please be patient...\n", flush=True)

    # Map-coverage warnings are temporarily suppressed from stdout while a
    # broader compatible map is unavailable. check_map_coverage() remains
    # available to diagnostics and tests; endpoint clamping is unchanged.

    layouts, generated_images = {}, []
    # STEP 4: Parallel Processing Loop
    with ThreadPoolExecutor(max_workers=multiprocessing.cpu_count()) as executor:
        futures = {executor.submit(thread_chromosome, c, match_pairs, individuals, FILES_PATH,
                   dmap_source.loc[dmap_source["Chromosome"] == c].sort_values("Position")["Position"].values,
                   dmap_source.loc[dmap_source["Chromosome"] == c].sort_values("Position")["cM"].values,
                   chr_lens[c-1], SIBLINGS, config_params): c for c in chrom_list}

        chromosome_results = {}

        collected_segments = []

        for future in as_completed(futures):
            res = future.result()
            if not res:
                continue
            chromosome_results[res['chrom']] = res

        for chrom in sorted(chrom_list):
            res = chromosome_results.get(chrom)
            if not res:
                continue
            print(f"Chromosome {chrom} now merging into Excel...", flush=True)

            # Select or create the worksheet for this chromosome
            ws = wb.create_sheet(f'Chr{chrom}')
            layout = res['layout']
            layouts[ws.title] = layout
            generated_images.extend(res['generated_images'])
            if not COUSINS:
                ws.cell(1,1).value, ws.cell(2,1).value = RESOLUTION, ARP_TOLERANCE
                ws.cell(4,1).value = 4 if requested_mode == 'lmo' else (3 if requested_mode == 'cm' else (2 if CHROM_TRUE_SIZE else 1))
                if AUTO_REC_PNTS:
                    ws.cell(5,1).value = 1

            ws.freeze_panes = f"{cl(cs(FREEZE_COLUMN)+1)}1"
            format_sheet(ws)
            last_col = 8+len(layout['widths'])
            image_row = 3
            if not COUSINS:
                set_columns(ws, layout, SCALE_ON)
            else:
                base_row = last_rows[ws.title]+3
                graphic_row = graphic_rows[ws.title]
                image_row = graphic_row
                if max(base_row+sum(len(dx)+len(ds)+6 for _, dx, ds in res['tables']),
                       graphic_row+len(res['pair_images'])*2) > 1048576:
                    raise ValueError('Cousin append exceeds Excel row limit')
                ws.cell(base_row, 2, 'Cousin comparisons')

            # Write data tables and images to Excel
            for p_name, dx, ds in res['tables']:
                paste_tables(ws, dx, ds, p_name, FIR_TABLES, SHOW_NO_MATCHES)
                collected_segments.append((chrom, p_name, dx, ds))

            for p_name, dplot_len in res['pair_images']:
                if not SHOW_NO_MATCHES and p_name not in res['dxtot_pairs']:
                    continue
                row = image_row
                image_row += 2
                ws.cell(row, 7, p_name).alignment = Alignment(horizontal='center')
                if not COUSINS:
                    ws.column_dimensions['G'].width = max(ws.column_dimensions['G'].width, len(p_name)+2)
                add_image(ws, f'{wdir}{p_name} {chrom}.png', row, layout)
            if SCALE_ON and not COUSINS:
                add_image(ws, f'{wdir}scale {chrom}.png', 1, layout)


            # Post-processing: Add Recombination Points and Formatting
            if not COUSINS:
                if AUTO_REC_PNTS:
                    add_rp_labels(ws, layout, res['rp_labels'], SIBLINGS,
                                  decisions=res.get('rp_label_decisions') or res.get('rp_decisions'))
                    if res.get('chromosome_inference') is not None:
                        from vp_fir_quality import add_fir_provenance_comments
                        add_fir_provenance_comments(ws, res['chromosome_inference'])
                    line_cell = ws.cell(3, 1)
                    if isinstance(line_cell, Cell):
                        line_cell.value = last_col
                    add_chroms(ws, last_col, SIBLINGS, AUTO_REC_PNTS)
                    add_borders(ws, last_col)
                else:
                    add_chroms(ws, last_col, SIBLINGS, AUTO_REC_PNTS)
                    add_borders(ws, last_col)

    # Sort worksheets in numeric chromosome order (Chr1, Chr2, ..., Chr23).
    def _sheet_sort_key(title):
        if title.startswith("Chr") and title[3:].isdigit():
            return (0, int(title[3:]))
        return (1, title)

    sorted_titles = sorted((ws.title for ws in wb.worksheets), key=_sheet_sort_key)
    for idx, title in enumerate(sorted_titles):
        target_sheet = wb[title]
        wb.move_sheet(target_sheet, idx - wb.index(target_sheet))

    if SAVE_SEG_FILES:
        # Final Save and Cleanup
        export_segments(collected_segments, WORKING_DIRECTORY, EXCEL_FILE_NAME, {
            'siblings': SIBLINGS, 'phased_files': PHASED_FILES, 'cousins': COUSINS,
            'evil_twins': EVIL_TWINS, 'chromosomes': CHROMOSOMES or list(range(1, 24)),
            'hir_cutoff': HIR_CUTOFF, 'fir_cutoff': FIR_CUTOFF,
            'x_hir_cutoff': X_HIR_CUTOFF, 'x_fir_cutoff': X_FIR_CUTOFF,
            'hir_snp_min': HIR_SNP_MIN, 'fir_snp_min': FIR_SNP_MIN,
            'mm_dist': MM_DIST, 'no_call': NO_CALL, 'repair_files': REPAIR_FILES,
            'unknown_snps': UNKNOWN_SNPS,
            'rp_set_rules': RP_SET_RULES,
            'merge_files': MERGE_FILES,
        })

    ensure_visible_worksheet(wb)
    if COUSINS:
        append_workbook(xlname, wb)
    else:
        from io import BytesIO
        import zipfile
        write_layouts(wb, layouts)
        buffer = BytesIO()
        wb.save(buffer)
        with zipfile.ZipFile(buffer) as archive:
            write_archive(xlname, {name: archive.read(name) for name in archive.namelist()})
    if RP_SET_RULES == 'improved' and not COUSINS:
        from vp_recombination import write_decisions
        decisions_path = os.path.join(WORKING_DIRECTORY, EXCEL_FILE_NAME+'_rp_decisions.json')
        write_decisions(decisions_path, chromosome_results)
        print('[VP_RP] Decisions: '+decisions_path, flush=True)
    delete_images(generated_images)
    total_time = time.time() - start_time
    print(f"\nTotal elapsed time = {total_time//60:.0f} min {total_time % 60: .0f} sec.", flush=True)
    print("\nFinished", flush=True)
