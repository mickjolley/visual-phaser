"""Lossless evidence storage and actual spawned-process comparison regressions."""
import io
import json
import os
import gc
import shutil
from types import SimpleNamespace
import weakref
from pathlib import Path
import time
from itertools import combinations

import numpy as np
import pytest

from synthetic import make_project
from visual_phaser.ingestion import load_kit
from visual_phaser.packed import COLORS, PackedRows, CompressedRows, write_json
from visual_phaser.parallel import comparison_pool, comparisons, comparison_sequence
from visual_phaser.project import decode_metadata, encode_metadata
from visual_phaser.runner import compare_pair, run, worker_count
from visual_phaser.project import read_metadata
from visual_phaser.render import chromosome_image


def report(value):
    stream = io.StringIO()
    write_json(stream, value)
    return json.loads(stream.getvalue())


def worker_identity(folder):
    """Rendezvous forces two simultaneous processes, rather than a serial fallback."""
    Path(folder, "pid-"+str(os.getpid())).touch()
    deadline = time.monotonic()+20
    while len(list(Path(folder).glob("pid-*"))) < 2:
        if time.monotonic() > deadline:
            raise RuntimeError("Second comparison process did not start")
        time.sleep(.01)
    return os.getpid()


def test_packed_evidence_is_lossless_and_five_bytes_per_marker():
    positions = np.arange(1, 100001, dtype="<u4")
    states = np.array(COLORS)[np.arange(len(positions)) % 4]
    rows = PackedRows.markers(positions, states)
    assert rows.coordinates.nbytes + rows.codes.nbytes == len(positions)*5
    project = {"schema": 1, "chromosomes": {"1": {"tracks": {"pair": {
        "raw_states": rows, "states": PackedRows.intervals([[1, 10, "yellow"], [11, 20, "grey"]])}}}}}
    encoded = list(encode_metadata(project))
    assert all(len(chunk) <= 30000 for chunk in encoded)
    restored = decode_metadata(encoded)["chromosomes"]["1"]["tracks"]["pair"]
    assert np.array_equal(restored["raw_states"].coordinates[:, 0], positions)
    assert np.array_equal(restored["raw_states"].codes, rows.codes)
    assert report(restored["states"]) == [[1, 10, "yellow"], [11, 20, "grey"]]
    assert report(rows[:4]) == [[1, "grey"], [2, "crimson"], [3, "yellow"], [4, "limegreen"]]


def test_legacy_list_metadata_remains_readable():
    project = {"schema": 1, "chromosomes": {"1": {"tracks": {"pair": {
        "raw_states": [[100, "yellow"], [200, "grey"]], "states": [[100, 150, "yellow"]]}}}}}
    restored = decode_metadata([json.dumps(project)])
    track = restored["chromosomes"]["1"]["tracks"]["pair"]
    assert isinstance(track["raw_states"], PackedRows)
    assert report(track) == project["chromosomes"]["1"]["tracks"]["pair"]


@pytest.mark.parametrize("hardware, expected", [(None, 1), (1, 1), (2, 1), (3, 1), (4, 2), (12, 10)])
def test_default_workers_leave_two_hardware_threads_free(monkeypatch, hardware, expected):
    monkeypatch.setattr("visual_phaser.runner.os.cpu_count", lambda: hardware)
    assert worker_count(SimpleNamespace(), 50) == expected
    assert worker_count(SimpleNamespace(MAX_WORKERS=None), 50) == expected
    assert worker_count(SimpleNamespace(MAX_WORKERS=3), 2) == 2


@pytest.mark.parametrize("value", [0, -2, True, 1.5, "auto"])
def test_invalid_worker_override_is_rejected(value):
    with pytest.raises(ValueError, match="MAX_WORKERS"):
        worker_count(SimpleNamespace(MAX_WORKERS=value), 10)


@pytest.mark.parametrize("preset", ["legacy", "improved"])
def test_cousin_graphics_match_full_analysis_without_rp_diagnostics(tmp_path, vp, monkeypatch, preset):
    cfg = make_project(tmp_path)
    cfg.REPAIR_FILES, cfg.GENETICS_PRESET = True, preset
    pair = ("sib-A", "cousin-X")
    dna = {kit: load_kit(kit, cfg.FILES_PATH)[0] for kit in pair}
    args = (pair, 1, dna, cfg, [1, 10000000], [0., 30.], vp)
    full = compare_pair(*args)
    cfg._GRAPHICS_ONLY = True
    def fail(*args, **kwargs):
        pytest.fail("Cousin graphics must not generate RP candidates")
    monkeypatch.setattr("visual_phaser.runner.segment_candidates", fail)
    light = compare_pair(*args)
    assert "raw_states" not in light
    assert not light["candidates"] and not light["repair_log"]
    assert light["segments"] == [{key: s[key] for key in
                                   ("type", "chromosome", "start", "end", "snps", "cm", "reported")}
                                  for s in full["segments"] if s["reported"]]
    assert report(light["states"]) == report(full["states"])
    assert isinstance(light["states"], CompressedRows)
    refs = []
    original = CompressedRows.unpack
    def observe(self):
        expanded = original(self)
        refs.append(weakref.ref(expanded))
        return expanded
    monkeypatch.setattr(CompressedRows, "unpack", observe)
    chromosome_image(light, [0, 5000000], [0., 750.], tmp_path / "light.png")
    chromosome_image(full, [0, 5000000], [0., 750.], tmp_path / "full.png")
    assert (tmp_path / "light.png").read_bytes() == (tmp_path / "full.png").read_bytes()
    gc.collect()
    assert refs and all(ref() is None for ref in refs)


def test_five_cousins_retain_only_compressed_drawing_sources(tmp_path, vp):
    cfg = make_project(tmp_path, chromosomes=(1, 2))
    run(cfg, vp)
    path = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    reference = read_metadata(path)
    cousins = ["cousin-X"]+["cousin-%s" % i for i in range(4)]
    for cousin in cousins[1:]:
        shutil.copyfile(Path(cfg.FILES_PATH) / "cousin-X_raw_dna.txt",
                        Path(cfg.FILES_PATH) / (cousin+"_raw_dna.txt"))
    cfg.COUSINS = cousins
    run(cfg, vp)
    project = read_metadata(path)
    for chrom, data in project["chromosomes"].items():
        assert data["boundaries"] == reference["chromosomes"][chrom]["boundaries"]
        assert data["candidates"] == reference["chromosomes"][chrom]["candidates"]
        tracks = [t for t in data["tracks"].values() if t.get("graphics_only")]
        assert len(tracks) == 15
        for track in tracks:
            assert "raw_states" not in track
            assert not track["candidates"] and not track["repair_log"]
            assert isinstance(track["states"], CompressedRows)
    report_path, = Path(cfg.WORKING_DIRECTORY).glob("synthetic_run_*_segments.json")
    comparisons = json.loads(report_path.read_text())["comparisons"]
    assert len(comparisons) == 30
    assert all("states" not in c and "raw_states" not in c for c in comparisons)
    run(cfg, vp, realign="1")
    assert len(read_metadata(path)["chromosomes"]["1"]["tracks"]) == 18


@pytest.mark.parametrize("preset", ["improved", "legacy"])
def test_spawned_comparisons_match_serial_and_release_parent_inputs(tmp_path, vp, preset):
    cfg = make_project(tmp_path, chromosomes=(1, 2))
    cfg.GENETICS_PRESET, cfg.REPAIR_FILES = preset, True
    dna = {kit: load_kit(kit, cfg.FILES_PATH)[0] for kit in cfg.SIBLINGS}
    pairs = list(combinations(cfg.SIBLINGS, 2))
    bp, cm = np.array([1, 10000000]), np.array([0., 30.])
    expected = {chrom: [report(compare_pair(p, chrom, dna, cfg, bp, cm, vp)) for p in pairs]
                for chrom in (1, 2)}
    with comparison_pool(dna, [1, 2], vp, 2) as (pool, folder, indices):
        assert not dna
        identities = [pool.submit(worker_identity, folder) for _ in range(2)]
        pids = {future.result(timeout=30) for future in identities}
        assert len(pids) == 2 and os.getpid() not in pids
        for chrom in (1, 2):
            actual = list(comparisons(pool, folder, indices, pairs, chrom, vars(cfg), bp, cm, 2))
            for result in actual:
                assert result.pop("worker_pid") != os.getpid()
            assert report(actual) == expected[chrom]
        # One pair still pipelines across chromosomes and can use both processes.
        import pandas as pd
        table = pd.DataFrame([[chrom, p, c] for chrom in (1, 2) for p, c in zip(bp, cm)],
                             columns=["Chromosome", "Position", "cM"])
        actual = list(comparison_sequence(pool, folder, indices, pairs[:1], [1, 2], vars(cfg), table, 2))
        for result in actual:
            assert result.pop("worker_pid") in pids
        assert report(actual) == [expected[1][0], expected[2][0]]
    assert not os.path.exists(folder)
