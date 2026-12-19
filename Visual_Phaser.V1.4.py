# -*- coding: utf-8 -*-
"""
Visual_Phaser.V1.3.2.py performs comparisons between siblings and cousins and
stores the results in a .xlsx file.

© 2026 Mick Jolley (mickj1948@gmail.com)

Optimized for speed using a Hybrid Multiprocessing + Multithreading Architecture.
- Multiprocessing: Distributes chromosome analysis across CPU cores.
- Multithreading: Handles concurrent file I/O (DNA loading) and image generation.

V1.3.2 skips a sibling or cousin when a chromosome is missing from its DNA file.
"""
import numpy as np
import pandas as pd
import sys
from itertools import combinations
import os
from PIL import Image, ImageDraw, ImageFont
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Border, Side, Alignment, PatternFill, Font
from openpyxl.utils.cell import column_index_from_string as cs
from openpyxl.utils import get_column_letter as cl
import time
import platform
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing
import threading
from typing import Any, cast
from openpyxl.cell.cell import Cell
from openpyxl.drawing.image import Image as XLImage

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
            df = df[~df['chromosome'].isin(['Y', 'M'])]
            df = df[df['chromosome'].str.isnumeric()]
            df['chromosome'] = df['chromosome'].astype(int)

            # Keep only valid genomic positions.
            df['position'] = pd.to_numeric(df['position'], errors='coerce')
            df = df.dropna(subset=['position'])
            df['position'] = df['position'].astype(int)
            
            # Filter for valid genetic letters or the designated no-call value
            valid_alleles = {"A", "T", "C", "G", no_call_val}
            df = df[df["allele1"].isin(valid_alleles) & df["allele2"].isin(valid_alleles)]

            if df.empty:
                last_error = f"{filname}: no usable autosomal rows after normalization/filtering."
                continue

            print(f"Loaded DNA file successfully: {filname} ({ind})", flush=True)
            result = (ind, df.sort_values(by='position').reset_index(drop=True))
            if return_error:
                return result + (None,)
            return result
        except Exception as e:
            last_error = f"{filname}: {e}"

    if return_error:
        return ind, None, last_error
    return ind, None

def apply_conditions_vectorized(al1x, al2x, al1y, al2y, no_call_val):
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

def scan_genomes_optimized(dm, chrom, hir_cutoff, fir_cutoff, hir_snp_min, fir_snp_min, mm_dist, dmap_positions, dmap_cms):
    """
    Identifies contiguous segments of matching DNA (HIR and FIR).
    Uses a genetic map (min_map.txt) to calculate distances in centiMorgans (cM).
    - dx: Half-identical regions (HIR)
    - ds: Fully-identical regions (FIR)
    """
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

def repair_files_optimized(dm, fir_snp_min, mm_dist):
    """
    Noise reduction: smooths over isolated mismatches or small segments.
    - Fills small gaps in limegreen segments.
    - Reassigns isolated crimson SNPs to yellow.
    """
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

    matches, positions = dtot.iloc[:, q+1].values, dtot['position'].values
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
        bar_changes = np.where(dplot['bar'].values[1:] != dplot['bar'].values[:-1])[0] + 1
        for idx in bar_changes:
            rps.append(idx)
            rnames.append(pair_name)

    # Linearize the chromosome if requested (stretches to standard length)
    if linear_chromosome:
        target_res = 10000 if resolution == 10 else 1000
        dplot_final = pd.DataFrame({'match': 'grey', 'bar': 'grey', 'position': np.linspace(0, chr_len, target_res + 1)})
        fracts = (dplot['position'].values / chr_len * target_res).round().astype(int)
        valid = (fracts >= 0) & (fracts <= target_res)
        dplot_final.loc[fracts[valid], 'match'] = dplot['match'].values[valid]
        dplot_final.loc[fracts[valid], 'bar'] = dplot['bar'].values[valid]
        dplot = dplot_final

    return dplot, rps, rnames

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

    dtot_parts, tables_data = [], []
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

        # Vectorized matching and optional repair
        dm["match"] = apply_conditions_vectorized(dm["allele1_1"].values, dm["allele2_1"].values,
                                                 dm["allele1_2"].values, dm["allele2_2"].values,
                                                 config_params['NO_CALL'])

        if config_params['REPAIR_FILES']:
            dm = repair_files_optimized(dm, config_params['FIR_SNP_MIN'], config_params['MM_DIST'])

        # Extract HIR and FIR segments
        dx, ds = scan_genomes_optimized(dm, chrom, hir_cutoff, fir_cutoff, config_params['HIR_SNP_MIN'],
                                       config_params['FIR_SNP_MIN'], config_params['MM_DIST'],
                                       map_positions, map_cms)

        tables_data.append((pair_name, dx, ds))
        dx['pair'], ds['pair'] = pair_name, pair_name
        dxtot = pd.concat([dxtot, dx], ignore_index=True)
        dstot = pd.concat([dstot, ds], ignore_index=True)
        dtot_parts.append(dm[['position', 'match']].rename(columns={'match': pair_name}))

    if not dtot_parts:
        return None

    # Combine all pair matches into a single chromosome master table
    dtot = dtot_parts[0]
    for part in dtot_parts[1:]:
        dtot = pd.merge(dtot, part, on='position', how='outer' if not config_params['MERGE_FILES'] else 'inner')
    dtot = dtot.fillna('grey').sort_values('position').reset_index(drop=True)

    # Step 3: Graphical Preparation and Image Saving. Uses threading for concurrent image saving.
    all_rps, all_rnames, pair_images = [], [], []
    wdir = config_params['WORKING_DIRECTORY'] + "/"
    last_dplot_len = 0

    with ThreadPoolExecutor(max_workers=4) as image_threads:
        for q, pair in enumerate(match_pairs):
            pair_name = f"{pair[0]}-{pair[1]}"
            if pair_name not in dtot.columns:
                continue

            dplot, rps, rnames = get_dplot_optimized(q, dtot, dxtot, dstot, pair_name, config_params['CHROM_TRUE_SIZE'],
                                                   config_params['RESOLUTION'], config_params['LINEAR_CHROMOSOME'],
                                                   chr_len, siblings)
            all_rps.extend(rps)
            all_rnames.extend(rnames)
            last_dplot_len = len(dplot)

            if q == 0 and config_params['SCALE_ON']:
                image_threads.submit(get_scale_img, dplot, chrom, wdir)

            image_threads.submit(get_image_file, dplot, pair_name, chrom, wdir)
            pair_images.append((pair_name, len(dplot)))

    return {
        'chrom': chrom, 'tables': tables_data, 'pair_images': pair_images,
        'arp_info': (all_rps, all_rnames, last_dplot_len),
        'dxtot_pairs': list(dxtot['pair'].unique()) if len(dxtot) > 0 else []
    }

def get_image_file(dplot, pair_name, chrom, wdir):
    """Generates and saves a visual representation of DNA matches for a sibling pair."""
    img = Image.new("RGB", (len(dplot), 35), color="white")
    draw = ImageDraw.Draw(img)
    colors, bars = dplot['match'].values, dplot['bar'].values
    for i in range(len(dplot)):
        draw.line([(i, 0), (i, 19)], fill=colors[i], width=0)  # SNP match row
        draw.line([(i, 20), (i, 34)], fill=bars[i], width=0)   # Segment row (Blue/Orange)
    img.save(f"{wdir}{pair_name} {chrom}.png")

def get_scale_img(dplot, chrom, wdir):
    """Generates a genomic scale image showing positions in Megabases (Mb)."""
    img = Image.new("RGB", (len(dplot) + 30, 35), color="white")
    draw = ImageDraw.Draw(img)
    if platform.system() == 'Windows':
        fnt, fnt1 = ImageFont.truetype("arial.ttf", 13), ImageFont.truetype("arial.ttf", 10)
    elif platform.system() == 'Darwin':
        fnt, fnt1 = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 13), ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 10)
    else:
        fnt, fnt1 = ImageFont.truetype(LINUX_FONT_STRING, 13), ImageFont.truetype(LINUX_FONT_STRING, 10)

    positions = dplot['position'].values
    for i, snp in enumerate(positions):
        if i % 50 == 0:
            draw.text((i, 5), f"{snp / 1000000:0.1f}\n|", font=fnt, fill="black")
        elif i % 5 == 0:
            draw.text((i, 21), '|', font=fnt1, fill="black")
    img.save(f"{wdir}scale {chrom}.png")

def _find_excel_font_candidates(font_name, linux_font_string=''):
    """Return candidate font paths/names matching the workbook Normal font across OSes."""
    name = (font_name or 'Calibri').strip().lower()
    candidates = []
    system = platform.system()

    if name == 'calibri':
        if system == 'Windows':
            candidates.extend(['calibri.ttf', 'Calibri.ttf'])
        elif system == 'Darwin':
            candidates.extend([
                '/Applications/Microsoft Excel.app/Contents/Resources/DFonts/Calibri.ttf',
                '/Library/Fonts/Microsoft/Calibri.ttf',
                '/System/Library/Fonts/Supplemental/Arial.ttf',
            ])
        else:
            candidates.extend([
                '/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf',
                '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
                '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                'Carlito-Regular.ttf',
                'LiberationSans-Regular.ttf',
                'DejaVuSans.ttf',
            ])
    else:
        candidates.append(f'{name}.ttf')

    if linux_font_string and os.path.isfile(linux_font_string):
        candidates.append(linux_font_string)

    return candidates


def get_excel_mdw(font_name='Calibri', font_size=11, linux_font_string='', dpi=96):
    """
    Estimate Excel's Maximum Digit Width (MDW, in logical 96-DPI pixels) for the
    workbook's Normal style font ('0'-'9'). Falls back to 7 px (Calibri 11pt).
    """
    size_px = max(1, round((font_size or 11) * dpi / 72.0))
    for candidate in _find_excel_font_candidates(font_name, linux_font_string):
        try:
            font = ImageFont.truetype(candidate, size_px)
            widths = [font.getlength(str(d)) for d in range(10)]
            mdw = max(widths)
            if mdw > 0:
                return max(1, int(round(mdw))), candidate
        except (OSError, ValueError):
            continue
    return 7, 'default-fallback'


def compute_scale_factor(mdw=7, total_px=None, num_cols=None):
    """
    Compute a single Excel SCALE_FACTOR (column width units per pixel) from MDW
    and optional RP column layout (compensating for Excel's 5 px per-column padding).
    """
    mdw = max(1.0, float(mdw))
    if total_px and num_cols and total_px > 0:
        usable = max(1.0, float(total_px) - 5.0 * float(num_cols))
        return round((usable / float(total_px)) / mdw, 4)
    return round((1.0 - 5.0 / 100.0) / mdw, 4)


def pixels_to_excel_width(target_px, mdw=7):
    """
    Convert a target column width in logical 96-DPI pixels to an Excel OOXML
    column width value using the inverse of Excel's rendering formula:
      - For target_px >= mdw + 5 (width >= 1): px = width * mdw + 5
      - For target_px <  mdw + 5 (width <  1): px = width * (mdw + 5)
    """
    mdw = max(1.0, float(mdw))
    px = max(0.0, float(target_px))
    if px == 0.0:
        return 0.0
    if px >= mdw + 5.0:
        return round((px - 5.0) / mdw * 256.0) / 256.0
    return round(px / (mdw + 5.0) * 256.0) / 256.0


def find_libreoffice_executable():
    """Return the path to LibreOffice's soffice binary if installed, else None."""
    for cmd in ('soffice', 'libreoffice'):
        found = shutil.which(cmd)
        if found:
            return found

    system = platform.system()
    candidates = []
    if system == 'Windows':
        candidates.extend([
            r'C:\Program Files\LibreOffice\program\soffice.exe',
            r'C:\Program Files (x86)\LibreOffice\program\soffice.exe',
        ])
    elif system == 'Darwin':
        candidates.append('/Applications/LibreOffice.app/Contents/MacOS/soffice')
    else:
        candidates.extend([
            '/usr/bin/soffice',
            '/usr/bin/libreoffice',
            '/usr/local/bin/soffice',
        ])

    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def _read_ods_column_widths_px(ods_path, num_cols):
    """Read imported column widths (converted from physical units to 96-DPI pixels) from an ODS file."""
    with zipfile.ZipFile(ods_path, 'r') as zf:
        content = zf.read('content.xml')
    root = ET.fromstring(content)
    ns = {
        'style': 'urn:oasis:names:tc:opendocument:xmlns:style:1.0',
        'table': 'urn:oasis:names:tc:opendocument:xmlns:table:1.0',
    }
    style_widths_mm = {}
    for st in root.findall(".//style:style[@style:family='table-column']", ns):
        name = st.attrib.get(f"{{{ns['style']}}}name")
        props = st.find('style:table-column-properties', ns)
        if props is None:
            continue
        w_str = props.attrib.get(f"{{{ns['style']}}}column-width", '').strip()
        if w_str.endswith('cm'):
            style_widths_mm[name] = float(w_str[:-2]) * 10.0
        elif w_str.endswith('mm'):
            style_widths_mm[name] = float(w_str[:-2])
        elif w_str.endswith('in'):
            style_widths_mm[name] = float(w_str[:-2]) * 25.4
        elif w_str.endswith('pt'):
            style_widths_mm[name] = float(w_str[:-2]) * 25.4 / 72.0

    widths_px = []
    for col_el in root.findall('.//table:table/table:table-column', ns):
        repeat = int(col_el.attrib.get(f"{{{ns['table']}}}number-columns-repeated", '1'))
        st_name = col_el.attrib.get(f"{{{ns['table']}}}style-name")
        mm = style_widths_mm.get(st_name)
        px = (mm * 96.0 / 25.4) if mm is not None else None
        widths_px.extend([px] * repeat)
        if len(widths_px) >= num_cols:
            break

    return widths_px[:num_cols]


def calibrate_libreoffice_widths(font_name='Calibri', font_size=11, sample_widths=(0.5, 1, 2, 5, 10, 20, 50, 100), timeout_sec=30):
    """
    Calibrate OOXML column widths against the installed LibreOffice Calc binary.

    Builds a temporary .xlsx workbook with openpyxl using known OOXML column
    widths (matching the workbook's Normal font), converts it to .ods via
    headless LibreOffice Calc, and reads back the exact physical column widths
    (in 96-DPI pixels) Calc produces on import.

    Returns (calibration_dict, None) on success, or (None, error_message) on failure.
    """
    soffice_path = find_libreoffice_executable()
    if not soffice_path:
        return None, 'LibreOffice executable not found'

    widths_in = sorted({float(w) for w in sample_widths if float(w) > 0})
    if len(widths_in) < 2:
        return None, 'Need at least two positive sample widths'

    try:
        with tempfile.TemporaryDirectory(prefix='vp_lo_cal_') as tmp:
            tmp_dir = Path(tmp)
            xlsx_path = tmp_dir / 'probe.xlsx'
            ods_path = tmp_dir / 'probe.ods'
            profile_dir = tmp_dir / 'lo_profile'
            profile_dir.mkdir(parents=True, exist_ok=True)

            probe_wb = Workbook()
            probe_ws = probe_wb.active
            probe_ws.title = 'Probe'
            probe_font = Font(name=font_name or 'Calibri', size=float(font_size or 11))
            for idx, w in enumerate(widths_in, start=1):
                probe_ws.column_dimensions[cl(idx)].width = w
                probe_ws.cell(1, idx).font = probe_font
            probe_wb.save(xlsx_path)

            cmd = [
                soffice_path,
                '--headless',
                '--nologo',
                '--nolockcheck',
                '--norestore',
                f'-env:UserInstallation={profile_dir.as_uri()}',
                '--convert-to', 'ods',
                '--outdir', str(tmp_dir),
                str(xlsx_path),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec)
            if proc.returncode != 0:
                detail = (proc.stderr or proc.stdout or f'exit code {proc.returncode}').strip()
                return None, f'soffice failed: {detail}'

            if not ods_path.is_file():
                return None, 'LibreOffice did not produce probe.ods'

            samples_px = _read_ods_column_widths_px(ods_path, len(widths_in))
            if len(samples_px) < len(widths_in) or any(p is None or p <= 0 for p in samples_px):
                return None, f'Incomplete column widths in probe.ods: {samples_px}'

            # Fit linear slope/intercept (OOXML width as a function of px) on the upper samples.
            fit_start = max(0, len(widths_in) - 4)
            slope, intercept = np.polyfit(samples_px[fit_start:], widths_in[fit_start:], 1)
            if slope <= 0:
                return None, f'Non-positive calibration slope: {slope}'

            return {
                'source': 'libreoffice',
                'soffice': soffice_path,
                'font_name': font_name or 'Calibri',
                'font_size': float(font_size or 11),
                'samples_px': [0.0] + [float(p) for p in samples_px],
                'samples_width': [0.0] + widths_in,
                'slope': float(slope),
                'intercept': float(intercept),
            }, None
    except subprocess.TimeoutExpired:
        return None, f'LibreOffice calibration timed out after {timeout_sec}s'
    except Exception as exc:
        return None, f'{type(exc).__name__}: {exc}'


def pixels_to_libreoffice_width(target_px, lo_calibration):
    """
    Convert a target column width in logical 96-DPI pixels to an OOXML column
    width value using a calibration dict from calibrate_libreoffice_widths().
    """
    px = max(0.0, float(target_px))
    if px == 0.0:
        return 0.0

    samples_px = lo_calibration['samples_px']
    samples_width = lo_calibration['samples_width']
    if px <= samples_px[-1]:
        raw_width = float(np.interp(px, samples_px, samples_width))
    else:
        raw_width = float(lo_calibration['slope']) * px + float(lo_calibration['intercept'])

    raw_width = max(0.0, raw_width)
    return round(raw_width * 256.0) / 256.0


def do_arp_main(ws, rps_list, rnames_list, dplot_len, siblings, auto_rp_assign, resolution, arp_tolerance, mdw=None, lo_calibration=None):
    """
    Auto-Recombination Point (ARP) assignment.
    Calculates where chromosomal crossovers likely occurred based on data from all sibling pairs.
    Sets Excel column widths based on recombination block lengths.
    """
    rcomb_list = list(zip(rps_list, rnames_list))
    next_line = find_next_line(ws, 7, 3)
    arp_row = next_line + len(siblings) * 3
    rps_list = sorted(list(set(rps_list)))
    rps_list = [0] + rps_list + [dplot_len - 1]

    rpsf = []
    arp_tol = arp_tolerance * resolution
    for num in rps_list:
        if not any(abs(num - x) < arp_tol for x in rpsf):
            rpsf.append(num)

    rpsf_diff = np.subtract(rpsf[1:], rpsf[:-1])
    if lo_calibration is None and mdw is None:
        base_font = ws.cell(1, 1).font
        mdw, _ = get_excel_mdw(base_font.name or 'Calibri', base_font.size or 11, LINUX_FONT_STRING)
    for i, rp in enumerate(rpsf_diff):
        if lo_calibration is not None:
            col_width = pixels_to_libreoffice_width(rp, lo_calibration)
        else:
            col_width = pixels_to_excel_width(rp, mdw)
        ws.column_dimensions[cl(8 + i)].width = col_width
        ws.cell(arp_row, 8 + i).value = rp
        ws.cell(arp_row, 8 + i).alignment = Alignment(horizontal='center')
    ws.cell(arp_row, 7).value = 'Column Width'
    ws.cell(arp_row, 7).alignment = Alignment(horizontal='center')

    # Assign blocks to specific siblings if auto-assignment is enabled
    if auto_rp_assign and len(siblings) > 2:
        for i, rp in enumerate(rpsf[1:-1]):
            matches = [rn[1].split('-') for rn in rcomb_list if abs(rn[0] - rp) < arp_tol]
            flat = [s for pair in matches for s in pair]
            if flat:
                keymax = Counter(flat).most_common(1)[0][0]
                cell = ws.cell(arp_row - 3 * len(siblings), 8 + i)
                cell.value, cell.alignment, cell.font = keymax, Alignment(horizontal='right'), Font(bold=True)
    return len(rpsf_diff) + 8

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

def paste_image_main(fflag, ws, pair_name, chrom, q, wdir, cousins, scale_on, show_no_matches, dxtot_pairs, im_width, dplot_len):
    """Inserts the generated DNA match images into the Excel worksheet."""
    if q == 0 and not cousins and scale_on:
        ws.add_image(XLImage(f"{wdir}scale {chrom}.png"), ws.cell(1, 8).coordinate)
    if not show_no_matches and pair_name not in dxtot_pairs:
        return
    if len(pair_name) > ws.column_dimensions["G"].width:
        ws.column_dimensions["G"].width = len(pair_name) + 2

    img = XLImage(f"{wdir}{pair_name} {chrom}.png")
    if cousins:
        # Scale image if working with cousins in an existing file
        img.width = img.width * im_width / dplot_len
        if fflag[chrom]:
            next_line = find_next_line(ws, 7, 3)
            fflag[chrom] = False
        else:
            next_line = find_next_line(ws, 7, 2)
    else:
        # Normal sibling placement (offset by 2 rows from previous)
        next_line = 3 if q == 0 else find_next_line(ws, 7, 2)

    ws.add_image(img, ws.cell(next_line, 8).coordinate)
    cell = ws.cell(next_line, 7)
    cell.value, cell.alignment = pair_name, Alignment(horizontal="center")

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

def delete_images(wdir):
    """Clean up: removes temporary .png files generated during the run."""
    for f in os.listdir(wdir):
        if f.endswith(".png"):
            os.remove(os.path.join(wdir, f))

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
    painter = table[table["Type"] == "HIR"][["Chr", "Start", "End", "cM", "SNPs", "Pair"]].copy()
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
    FILES_PATH, WORKING_DIRECTORY, MAP_PATH = map(os.path.normpath, [FILES_PATH, WORKING_DIRECTORY, MAP_PATH])
    wdir = WORKING_DIRECTORY + "/"

    # Load or create the Excel workbook
    xlname = os.path.join(wdir, f"{EXCEL_FILE_NAME}.xlsx")
    wb = load_workbook(xlname) if COUSINS else Workbook()
    if not COUSINS:
        del wb["Sheet"]
    else:
        chroms = [c for c in wb.sheetnames if c.startswith("Chr")]
        ws0 = wb[chroms[0]]

    # Pre-flight check: ensure all requested individuals have DNA files
    if not COUSINS:
        individuals = list(set(SIBLINGS) | set(PHASED_FILES) | set(EVIL_TWINS) | set(COUSINS))
    else:
        SIBLINGS = [str(ws0.cell(i,7).value) for i in range(1, ws0.max_row + 1) if ws0.cell(i,7).value and '-' not in str(ws0.cell(i,7).value) and ws0.cell(i,7).value != 'Column Width']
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
        RESOLUTION, ARP_TOLERANCE, mode = ws0.cell(1,1).value, ws0.cell(2,1).value, ws0.cell(4,1).value
        LINEAR_CHROMOSOME, CHROM_TRUE_SIZE, AUTO_REC_PNTS = (mode == 3), (mode == 2), (ws0.cell(5,1).value == 1)
        match_pairs = [(s, c) for s in SIBLINGS for c in COUSINS if s != c]
        CHROMOSOMES = [int(c[3:]) for c in chroms]
    else:
        # Generate combinations for Sibling pairs and Phased files
        match_pairs = list(combinations(SIBLINGS, 2)) + list(combinations(PHASED_FILES, 2))
        for sib in SIBLINGS:
            for etw in EVIL_TWINS:
                if sib not in etw:
                    match_pairs.append((sib, etw))
        if LINEAR_CHROMOSOME:
            AUTO_REC_PNTS = False

    config_params = {
        'HIR_CUTOFF': HIR_CUTOFF, 'FIR_CUTOFF': FIR_CUTOFF, 'X_HIR_CUTOFF': X_HIR_CUTOFF, 'X_FIR_CUTOFF': X_FIR_CUTOFF,
        'HIR_SNP_MIN': HIR_SNP_MIN, 'FIR_SNP_MIN': FIR_SNP_MIN, 'MM_DIST': MM_DIST, 'NO_CALL': NO_CALL,
        'REPAIR_FILES': REPAIR_FILES, 'MERGE_FILES': MERGE_FILES, 'RESOLUTION': RESOLUTION, 'SCALE_ON': SCALE_ON,
        'CHROM_TRUE_SIZE': CHROM_TRUE_SIZE, 'LINEAR_CHROMOSOME': LINEAR_CHROMOSOME, 'WORKING_DIRECTORY': WORKING_DIRECTORY
    }

    chrom_list = [int(c) for c in CHROMOSOMES] if CHROMOSOMES else list(range(1, 24))
    print(f"\nProcessing {len(chrom_list)} chromosomes using Threads and Multiprocessing...\nThis will take a few seconds. Please be patient...\n", flush=True)

    # np.interp clamps rather than raising, so a segment reaching past the mapped
    # region is measured against a boundary value. Warn per chromosome instead of
    # letting a silently shortened cM length reach an output table.
    for c in chrom_list:
        chrom_map = dmap_source[dmap_source["Chromosome"] == c].sort_values("Position")["Position"].values
        loaded = np.concatenate([
            dna.loc[dna['chromosome'] == c, 'position'].values
            for dna in worker_dna_cache.values() if dna is not None
        ]) if worker_dna_cache else np.array([])
        coverage_warning = check_map_coverage(c, loaded, chrom_map)
        if coverage_warning:
            print(f"[VP_MAP_WARNING] {coverage_warning}", flush=True)

    # STEP 4: Parallel Processing Loop
    with ThreadPoolExecutor(max_workers=multiprocessing.cpu_count()) as executor:
        futures = {executor.submit(thread_chromosome, c, match_pairs, individuals, FILES_PATH,
                   dmap_source[dmap_source["Chromosome"] == c].sort_values("Position")["Position"].values,
                   dmap_source[dmap_source["Chromosome"] == c].sort_values("Position")["cM"].values,
                   chr_lens[c-1], SIBLINGS, config_params): c for c in chrom_list}

        chromosome_results = {}
        
        collected_segments = []
        excel_mdw = None
        lo_calibration = None
        lo_calibration_attempted = False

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
            if COUSINS:
                ws = wb[f"Chr{chrom}"]
                ws_images = cast(list[Any], getattr(ws, "_images", []))
                im_width, last_col = (ws_images[1].width if len(ws_images) > 1 else 100), ws.max_column - 1
            else:
                ws = wb.create_sheet(f"Chr{chrom}")
                ws.cell(1,1).value, ws.cell(2,1).value = RESOLUTION, ARP_TOLERANCE
                ws.cell(4,1).value = 3 if LINEAR_CHROMOSOME else (2 if CHROM_TRUE_SIZE else 1)
                if AUTO_REC_PNTS:
                    ws.cell(5,1).value = 1
                im_width = 0

            ws.freeze_panes = f"{cl(cs(FREEZE_COLUMN)+1)}1"
            format_sheet(ws)

            # Write data tables and images to Excel
            for p_name, dx, ds in res['tables']:
                paste_tables(ws, dx, ds, p_name, FIR_TABLES, SHOW_NO_MATCHES)
                collected_segments.append((chrom, p_name, dx, ds))
                
            fflag = [True] * 24

            for q, (p_name, dplot_len) in enumerate(res['pair_images']):
                paste_image_main(fflag, ws, p_name, chrom, q, wdir, COUSINS, SCALE_ON, SHOW_NO_MATCHES, res['dxtot_pairs'], im_width, dplot_len)
               

            # Post-processing: Add Recombination Points and Formatting
            if not COUSINS:
                if AUTO_REC_PNTS:
                    if not lo_calibration_attempted:
                        lo_calibration_attempted = True
                        base_font = ws.cell(1, 1).font
                        font_name = base_font.name or 'Calibri'
                        font_size = base_font.size or 11
                        lo_calibration, lo_err = calibrate_libreoffice_widths(font_name, font_size)
                        if lo_calibration is not None:
                            print(
                                f"[VP_SCALE] Auto-determined LibreOffice Calc column widths "
                                f"(via {lo_calibration['soffice']}, font: {font_name} {font_size:g}pt, "
                                f"slope={lo_calibration['slope']:.6f}, intercept={lo_calibration['intercept']:.4f}).",
                                flush=True,
                            )
                        else:
                            excel_mdw, font_used = get_excel_mdw(font_name, font_size, LINUX_FONT_STRING)
                            default_sf = compute_scale_factor(excel_mdw)
                            print(
                                f"[VP_SCALE] LibreOffice Calc calibration unavailable ({lo_err}); "
                                f"falling back to Excel MDW={excel_mdw} px (font: {font_name} {font_size:g}pt via {font_used}); "
                                f"default SCALE_FACTOR={default_sf}.",
                                flush=True,
                            )
                    rps_list, rnames_list, dplot_len = res['arp_info']
                    last_col = do_arp_main(ws, rps_list, rnames_list, dplot_len, SIBLINGS, AUTO_RP_ASSIGN, RESOLUTION, ARP_TOLERANCE, mdw=excel_mdw, lo_calibration=lo_calibration)
                    line_cell = ws.cell(3, 1)
                    if isinstance(line_cell, Cell):
                        line_cell.value = last_col
                    add_chroms(ws, last_col, SIBLINGS, AUTO_REC_PNTS)
                    add_borders(ws, last_col)
                else:
                    add_chroms(ws, 50, SIBLINGS, AUTO_REC_PNTS)
                    add_borders(ws, 50)
            else:
                add_borders(ws, last_col if AUTO_REC_PNTS else 50)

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
            'merge_files': MERGE_FILES,
        })
    
    ensure_visible_worksheet(wb)
    wb.save(xlname)
    delete_images(wdir)
    total_time = time.time() - start_time
    print(f"\nTotal elapsed time = {total_time//60:.0f} min {total_time % 60: .0f} sec.", flush=True)
    print("\nFinished", flush=True)
