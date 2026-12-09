"""Spawn-safe workers with bounded, chromosome-local input and result queues."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
import importlib.util
import multiprocessing
import os
import sys
from pathlib import Path
import tempfile
from types import SimpleNamespace

import pandas as pd


_engine = None


def initialize_engine(engine_path):
    global _engine
    if getattr(sys, "frozen", False):
        _engine = sys.modules["__main__"]
        if not hasattr(_engine, "legacy_classify"):
            raise RuntimeError("Packaged worker is missing the Visual Phaser engine")
        return
    argv, override = sys.argv, os.environ.pop("VP_CONFIG_PATH", None)
    try:
        sys.argv = [engine_path]
        spec = importlib.util.spec_from_file_location("vp_worker_engine", engine_path)
        if spec is None or spec.loader is None:
            raise ImportError("Cannot load Visual Phaser worker engine: " + str(engine_path))
        _engine = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_engine)
    finally:
        sys.argv = argv
        if override is not None:
            os.environ["VP_CONFIG_PATH"] = override


def compare_task(folder, pair, chrom, parameters, bp, cm):
    from .runner import compare_pair
    dna = {kit: pd.read_pickle(Path(folder) / (str(index)+"-"+str(chrom)+".pkl"))
           for index, kit in pair}
    result = compare_pair(tuple(kit for _, kit in pair), chrom, dna,
                          SimpleNamespace(**parameters), bp, cm, _engine)
    result["worker_pid"] = os.getpid()
    return result


@contextmanager
def comparison_pool(dna, selected, engine, workers):
    # Stage once, then release the parent's full genomes BEFORE spawning workers.
    # Tasks contain paths and settings, never whole-genome DataFrames.
    with tempfile.TemporaryDirectory(prefix="vp-worker-inputs-") as folder:
        kit_indices = {kit: i for i, kit in enumerate(dna)}
        for index, kit in enumerate(list(dna), 1):
            print("[VP_PROGRESS] Preparing worker input %s/%s: %s" % (index, len(kit_indices), kit), flush=True)
            frame = dna.pop(kit)
            for chrom in selected:
                subset = frame.loc[frame.chromosome == chrom].copy()
                subset.attrs = {}
                for column in ("allele1", "allele2"):
                    subset[column] = subset[column].astype("category")
                subset.to_pickle(Path(folder) / (str(kit_indices[kit])+"-"+str(chrom)+".pkl"))
                del subset
            del frame
        print("[VP_PROGRESS] DNA inputs prepared; launching comparison workers...", flush=True)
        with ProcessPoolExecutor(max_workers=workers,
                                 mp_context=multiprocessing.get_context("spawn"),
                                 initializer=initialize_engine,
                                 initargs=(str(Path(engine.__file__).resolve()),)) as pool:
            yield pool, folder, kit_indices


def comparisons(pool, folder, indices, pairs, chrom, parameters, bp, cm, workers):
    """At most one outstanding result per worker; retain configured pair order."""
    tasks = ((folder, [(indices[k], k) for k in pair], chrom, parameters, bp, cm) for pair in pairs)
    yield from ordered_results(pool, tasks, workers)


def comparison_sequence(pool, folder, indices, pairs, selected, parameters, map_table, workers):
    """Pipeline chromosomes too, including projects with just one pair."""
    def tasks():
        for chrom in selected:
            group = map_table[map_table.Chromosome == chrom]
            bp, cm = group.Position.to_numpy(), group.cM.to_numpy()
            for pair in pairs:
                yield folder, [(indices[k], k) for k in pair], chrom, parameters, bp, cm
    yield from ordered_results(pool, tasks(), workers)


def ordered_results(pool, tasks, workers):
    pending = []
    iterator = iter(tasks)
    for _ in range(workers):
        task = next(iterator, None)
        if task is not None:
            pending.append(pool.submit(compare_task, *task))
    while pending:
        result = pending.pop(0).result()
        yield result
        task = next(iterator, None)
        if task is not None:
            pending.append(pool.submit(compare_task, *task))
