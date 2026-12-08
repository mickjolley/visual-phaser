import pandas as pd
import pytest

from visual_phaser.ingestion import decode_vcf, load_kit, merge_pair, normalize, resolve_file, validate_build


def test_normalization_and_duplicates(tmp_path):
    path = tmp_path / "label_raw_dna.csv"
    path.write_text('# genome build 37\nRSID,CHROMOSOME,POSITION,RESULT\nrs1,1,100,ga\nrs1,1,100,AG\nrs2,X,200,--\nrs3,1,300,A-\n')
    dna, meta = load_kit("stable-ID", tmp_path, explicit=path.name)
    assert len(dna) == 3
    assert dna.iloc[0].allele1 == "A" and dna.iloc[0].allele2 == "G"
    assert dna.iloc[-1].chromosome == 23
    assert set(dna.iloc[-1][["allele1", "allele2"]]) == {"X"}
    assert meta["id"] == "stable-ID"
    path.write_text(path.read_text() + "rs1,1,100,CC\n")
    with pytest.raises(ValueError, match="Conflicting duplicate"):
        load_kit("label", tmp_path)


def test_one_file_per_id_and_headerless_23andme(tmp_path):
    path = tmp_path / "A_raw_dna.txt"
    path.write_text('# genome build 37\n# rsid\tchromosome\tposition\tgenotype\nrs1\t1\t10\tAG\n')
    assert len(load_kit("A", tmp_path)[0]) == 1
    (tmp_path / "A_raw_dna_copy.txt").write_text(path.read_text())
    with pytest.raises(ValueError, match="exactly one"):
        resolve_file("A", tmp_path)


def test_upstream_vendor_filename_prefix_still_resolves(tmp_path):
    path = tmp_path / "37_H_Fred_raw_dna_chip.csv"
    path.write_text("synthetic fixture")
    assert resolve_file("Fred", tmp_path) == path
    assert resolve_file("stable-id", tmp_path, explicit=path.name) == path


def test_build_and_marker_mismatch():
    frame = pd.DataFrame({"rsid": ["rs1"], "chromosome": [1], "position": [100]})
    with pytest.raises(ValueError):
        validate_build(["# build 38"], frame)
    with pytest.raises(ValueError):
        validate_build([], frame)
    with pytest.raises(ValueError, match="marker"):
        validate_build(["# GRCh37"], frame, markers={"rs1": (1, 200)})
    assert validate_build(["# GRCh37"], frame, markers={"rs1": (1, 100)})["verified_markers"] == 1


def test_bundled_reference_anchor_detects_shared_wrong_build():
    # Cross-kit agreement is not sufficient: an independently pinned marker
    # detects the same wrong position even when metadata says build 37.
    frame = pd.DataFrame({"rsid": ["rs3094315"], "chromosome": [1], "position": [817186]})
    with pytest.raises(ValueError, match="Build-specific marker"):
        validate_build(["# genome build 37"], frame)
    frame["position"] = 752566
    assert validate_build(["# genome build 37"], frame)["verified_markers"] == 1


def test_vcf_explicit_gt_missing_allele_and_multiallelic(tmp_path):
    path = tmp_path / "test.vcf"
    path.write_text('##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n1\t100\trs1\tA\tC,G\t.\t.\t.\tDP:GT\t8:2/1\n1\t200\trs2\tA\tG\t.\t.\t.\tGT\t0/.\n1\t300\trs3\tA\tG\t.\t.\t.\tGT\t1\n')
    frame = decode_vcf(path)
    assert frame.iloc[0].allele1 == "G" and frame.iloc[0].allele2 == "C"
    assert frame.iloc[1].allele2 == "X"
    assert frame.iloc[2].allele1 == frame.iloc[2].allele2 == "X"
    path.write_text(path.read_text().replace("DP:GT", "DP:XX"))
    with pytest.raises(ValueError, match="explicit sample GT"):
        decode_vcf(path)


def test_multi_sample_vcf_requires_selection(tmp_path):
    path = tmp_path / "test.vcf"
    path.write_text('##fileformat=VCFv4.2\n#CHROM POS ID REF ALT QUAL FILTER INFO FORMAT S1 S2\n1 100 rs1 A C . . . GT 0/0 1/1\n')
    with pytest.raises(ValueError, match="sample"):
        decode_vcf(path)
    assert decode_vcf(path, "S2").allele1.iloc[0] == "C"


def test_no_overlap_is_per_pair():
    a = normalize(pd.DataFrame([["a", 1, 10, "A", "A"]], columns=["rsid", "chromosome", "position", "allele1", "allele2"]))
    b = a.assign(rsid="b")
    assert merge_pair(a, b, 1)[1] == "INSUFFICIENT_OVERLAP"
    assert merge_pair(a, b, 2)[1] == "NO_DATA"
    assert len(merge_pair(a, a, 1)[0]) == 1


def test_vendor_marker_aliases_collapse_only_when_calls_agree():
    frame = pd.DataFrame([["rs2", 1, 10, "G", "A"], ["rs1", 1, 10, "A", "G"]],
                         columns=["rsid", "chromosome", "position", "allele1", "allele2"])
    resolved = normalize(frame)
    assert len(resolved) == 1
    assert resolved.rsid.iloc[0] == "rs1"
    assert resolved.attrs["alias_rows_collapsed"] == 1
    frame.loc[1, "allele1"] = "C"
    with pytest.raises(ValueError, match="Conflicting calls across marker aliases"):
        normalize(frame)
    masked = normalize(frame, conflict_policy="unknown")
    assert len(masked) == 1
    assert masked.allele1.iloc[0] == masked.allele2.iloc[0] == "X"
    assert len(masked.attrs["duplicate_conflicts"]) == 1


@pytest.mark.parametrize("missing_id", ["rs1", "rs2"])
def test_missing_alias_is_not_a_contradictory_called_genotype(missing_id):
    frame = pd.DataFrame([[missing_id, 1, 10, "X", "X"], ["rs2", 1, 10, "A", "G"]],
                         columns=["rsid", "chromosome", "position", "allele1", "allele2"])
    resolved = normalize(frame)
    assert len(resolved) == 1
    assert resolved.rsid.iloc[0] == "rs2"
    assert resolved.allele1.iloc[0] == "A" and resolved.allele2.iloc[0] == "G"
    assert not resolved.attrs["duplicate_conflicts"]
    assert len(resolved.attrs["duplicate_resolution_log"]) == 1
    frame.loc[0, "allele1"] = "C"
    with pytest.raises(ValueError, match="Conflicting"):
        normalize(frame)


def test_partial_aliases_never_reconstruct_an_unobserved_genotype():
    frame = pd.DataFrame([["rs1", 1, 10, "A", "X"], ["rs2", 1, 10, "G", "X"]],
                         columns=["rsid", "chromosome", "position", "allele1", "allele2"])
    resolved = normalize(frame)
    assert resolved.allele1.iloc[0] == resolved.allele2.iloc[0] == "X"
