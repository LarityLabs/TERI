#!/usr/bin/env python3
"""Independent data, math, Python, split, rights, and checksum verifier."""

from __future__ import annotations

import ast
import hashlib
import json
import math
import os
import subprocess
import sys
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "datasets" / "cleanroom-teri-synthetic-v2"
VALIDATION = OUT / "validation"
MANIFEST = Path(__file__).resolve().parent / "corpus_manifest.json"
V2_GENERATOR = Path(__file__).resolve().parent / "generate_v2.py"
TOOL_REPORT = Path(__file__).resolve().parent / "tool_validation.json"
DOMAINS = {"general_language", "mathematics", "programming", "holyc", "doldoc"}
EXPECTED_PER_DOMAIN = 200
SPLIT_FAMILY_RANGES = {
    "train": set(range(12)),
    "validation": set(range(12, 16)),
    "final_eval": set(range(16, 20)),
}


def fail(message: str) -> None:
    raise SystemExit(f"FAIL: {message}")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_ascii(path: Path) -> bytes:
    data = path.read_bytes()
    if any(byte > 0x7F for byte in data):
        fail(f"non-ASCII byte in {path}")
    return data


def math_answer(check: dict) -> int:
    op = check["op"]
    if op == "add": return check["a"] + check["b"]
    if op == "sub": return check["a"] - check["b"]
    if op == "mul": return check["a"] * check["b"]
    if op == "div": return check["a"] // check["b"]
    if op == "mod": return check["a"] % check["b"]
    if op == "mean3": return sum(check["values"]) // 3
    if op == "area": return check["a"] * check["b"]
    if op == "perimeter": return 2 * (check["a"] + check["b"])
    if op == "sequence": return check["first"] + check["step"] * check["index"]
    if op == "linear": return (check["rhs"] - check["b"]) // check["a"]
    if op == "percent": return check["percent"] * check["base"] // 100
    if op == "cm_to_mm": return check["cm"] * 10
    if op == "rate": return check["speed"] * check["time"]
    if op == "triangle": return check["base"] * check["height"] // 2
    if op == "square_perimeter": return 4 * check["side"]
    if op == "isqrt": return math.isqrt(check["square"])
    if op == "power": return check["base"] ** check["exponent"]
    if op == "two_step": return (check["rhs"] + check["b"]) // check["a"]
    if op == "ratio": return check["total"] // check["parts"] * check["share"]
    if op == "density": return check["mass"] // check["volume"]
    fail(f"unknown math operation {op}")


def lexical_set(text: str) -> set[str]:
    return set(text.lower().split())


def main() -> None:
    manifest_bytes = read_ascii(MANIFEST)
    manifest = json.loads(manifest_bytes)
    generator_bytes = read_ascii(V2_GENERATOR)
    if manifest.get("generator_sha256") != sha(generator_bytes):
        fail("generator hash differs from manifest")
    if manifest.get("rights_status") != "cleared_for_training":
        fail("root-reviewed rights status is missing")
    if manifest.get("license_basis") != "CC0-1.0 Universal; Larity Labs dedicates any rights it holds; no exclusive copyright claim":
        fail("root-reviewed CC0 rights basis changed unexpectedly")
    if "no-external-payload declaration" not in manifest.get("rights_review_note", ""):
        fail("root rights-review basis is missing")
    if "not intended as an alternative to or substitute for OpenAI models or services" not in manifest.get("terms_scope_note", ""):
        fail("user-stated noncompetitive project scope is missing")
    if manifest.get("external_materials") != []:
        fail("external source material is declared")
    if manifest.get("generator_does_not_train") is not True:
        fail("manifest must state that the corpus generator does not train a model")

    validation_path = Path(__file__).resolve().parent / "tool_validation.json"
    validation_bytes = validation_path.read_bytes()
    validation = json.loads(validation_bytes)
    validation_summary = manifest.get("validation_tools", {})
    if validation_summary.get("report_sha256") != sha(validation_bytes):
        fail("Aiwnios validation report hash mismatch")
    if validation_summary.get("validator_script_sha256") != validation.get("validator_script_sha256"):
        fail("Aiwnios validator script hash mismatch")
    for key in ("aiwnios_exe_sha256", "hcrt_sha256", "aiwnios_source_archive_sha256",
                "holyc_record_count", "holyc_suite_sha256", "holyc_exit_code",
                "doldoc_record_count", "doldoc_suite_sha256", "doldoc_exit_code"):
        if validation_summary.get(key) != validation.get(key):
            fail(f"Aiwnios validation metadata mismatch for {key}")
    if validation.get("holyc_record_count") != 200 or validation.get("holyc_exit_code") != 0:
        fail("Aiwnios HolyC validation is incomplete")
    if validation.get("doldoc_record_count") != 200 or validation.get("doldoc_exit_code") != 0:
        fail("Aiwnios DolDoc validation is incomplete")

    record_bytes = read_ascii(OUT / "records.jsonl")
    rows = [json.loads(line) for line in record_bytes.decode("ascii").splitlines() if line]
    if len(rows) != EXPECTED_PER_DOMAIN * len(DOMAINS):
        fail(f"expected 1000 records, found {len(rows)}")
    if set(row["domain"] for row in rows) != DOMAINS:
        fail("domain set differs")
    counts = Counter(row["domain"] for row in rows)
    if counts != Counter({domain: EXPECTED_PER_DOMAIN for domain in DOMAINS}):
        fail(f"per-domain count mismatch: {counts}")
    if len({row["id"] for row in rows}) != len(rows):
        fail("record ID collision")
    if len({row["text"] for row in rows}) != len(rows):
        fail("exact duplicate text")

    family_splits = manifest["family_splits"]
    seen_families: dict[str, set[str]] = defaultdict(set)
    split_counts = Counter()
    cross_split_shingles: dict[str, set[tuple[str, ...]]] = {}
    for row in rows:
        if row.get("rights_status") != "cleared_for_training":
            fail(f"rights state mismatch for {row['id']}")
        if row.get("license_basis") != manifest["license_basis"]:
            fail(f"license basis mismatch for {row['id']}")
        if row.get("author_tool_model") != manifest["author_tool_model"]:
            fail(f"author/tool/model mismatch for {row['id']}")
        if row.get("source_declaration") != manifest["source_declaration"]:
            fail(f"source declaration mismatch for {row['id']}")
        if row["source_declaration"] != "generator literals and deterministic transformations only; no external payload":
            fail(f"external material source declaration for {row['id']}")
        if not row["text"].isascii():
            fail(f"non-ASCII record text: {row['id']}")
        fi, variant = row["family_index"], row["variant"]
        if not 0 <= fi < 20 or not 0 <= variant < 10:
            fail(f"family/variant out of range for {row['id']}")
        expected_split = "train" if fi < 12 else "validation" if fi < 16 else "final_eval"
        if row["split"] != expected_split:
            fail(f"family split leak for {row['id']}")
        if family_splits.get(f"{row['domain']}:{row['family']}") != expected_split:
            fail(f"manifest family split mismatch for {row['id']}")
        seen_families[row["domain"] + ":" + row["split"]].add(row["family"])
        split_counts[row["split"]] += 1

        canonical = {key: value for key, value in row.items() if key != "record_sha256"}
        record_hash = sha(json.dumps(canonical, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii"))
        if row.get("record_sha256") != record_hash or manifest["record_hashes"].get(row["id"]) != record_hash:
            fail(f"record-level hash mismatch for {row['id']}")

        if row["domain"] == "mathematics":
            check = row["math_check"]
            answer = math_answer(check)
            if answer != check["answer"] or f"Answer: {answer}." not in row["text"]:
                fail(f"machine-verified answer mismatch for {row['id']}")
        if row["domain"] == "programming":
            code = row["python_code"]
            if not code.isascii():
                fail(f"non-ASCII Python code in {row['id']}")
            try:
                ast.parse(code)
            except SyntaxError as exc:
                fail(f"Python parse error for {row['id']}: {exc}")
            run = subprocess.run(
                [sys.executable, "-I", "-S", "-"], input=code.encode("ascii"),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5,
                cwd=OUT, env={"PATH": os.environ.get("PATH", "")},
            )
            actual = run.stdout.decode("ascii", errors="replace").rstrip("\r\n")
            if run.returncode != 0 or run.stderr or actual != row["expected_stdout"]:
                fail(f"Python execution mismatch for {row['id']}: rc={run.returncode}, out={actual!r}, err={run.stderr[:160]!r}")
        if row["domain"] == "holyc":
            if "Aiwnios-verified HolyC example (not original TempleOS)" not in row["text"]:
                fail(f"HolyC limitation label missing for {row['id']}")
            if row["holyc_code"] not in row["text"]:
                fail(f"HolyC source missing from text for {row['id']}")
        if row["domain"] == "doldoc":
            if row["doldoc_source"] not in row["text"]:
                fail(f"DolDoc source missing from text for {row['id']}")
            if not row["doldoc_source"].isascii():
                fail(f"non-ASCII DolDoc source in {row['id']}")

    if split_counts != Counter({"train": 600, "validation": 200, "final_eval": 200}):
        fail(f"split count mismatch: {split_counts}")
    for domain in DOMAINS:
        if len(seen_families[domain + ":train"]) != 12 or len(seen_families[domain + ":validation"]) != 4 or len(seen_families[domain + ":final_eval"]) != 4:
            fail(f"family allocation mismatch for {domain}")

    by_split = {split: [row for row in rows if row["split"] == split] for split in ("train", "validation", "final_eval")}
    for left, right in combinations(by_split, 2):
        for first, second in product(by_split[left], by_split[right]):
            words_a, words_b = lexical_set(first["text"]), lexical_set(second["text"])
            similarity = len(words_a & words_b) / max(1, len(words_a | words_b))
            if similarity >= 0.80:
                fail(f"near-duplicate token-set Jaccard {similarity:.3f} between {first['id']} and {second['id']}")

    expected_files = sorted(path.name for path in OUT.iterdir() if path.is_file())
    if set(expected_files) != set(manifest["files"]):
        fail("output file set differs from manifest")
    for name in expected_files:
        data = read_ascii(OUT / name)
        entry = manifest["files"][name]
        if len(data) != entry["bytes"] or sha(data) != entry["sha256"]:
            fail(f"file hash/size mismatch for {name}")
    for split in ("train", "validation", "final_eval"):
        expected_text = "\n\n".join(row["text"] for row in rows if row["split"] == split) + "\n"
        if (OUT / f"{split}.txt").read_bytes() != expected_text.encode("ascii"):
            fail(f"{split}.txt serialization mismatch")

    train_bytes = (OUT / "train.txt").stat().st_size
    if train_bytes < 100_000:
        fail(f"training slice is too small for the requested bounded pilot: {train_bytes} bytes")

    if not TOOL_REPORT.is_file():
        fail("Aiwnios validation report is missing")
    tool_report = json.loads(read_ascii(TOOL_REPORT))
    if tool_report.get("holyc_record_count") != 200 or tool_report.get("holyc_exit_code") != 0 or tool_report.get("holyc_marker") != "V2_HOLYC_ALL_200_OK":
        fail("HolyC validation evidence is incomplete")
    if tool_report.get("doldoc_record_count") != 200 or tool_report.get("doldoc_exit_code") != 0 or tool_report.get("doldoc_marker") != "V2_DOLDOC_PARSE_ALL_200_OK":
        fail("DolDoc validation evidence is incomplete")
    exe_path = ROOT / tool_report["aiwnios_exe"]
    if sha(exe_path.read_bytes()) != tool_report.get("aiwnios_exe_sha256"):
        fail("Aiwnios executable hash mismatch")
    if sha((exe_path.parent / "HCRT2.BIN").read_bytes()) != tool_report.get("hcrt_sha256"):
        fail("HCRT2.BIN hash mismatch")
    hc_suite = read_ascii(VALIDATION / "holyc_suite.HC")
    dd_suite = read_ascii(VALIDATION / "doldoc_suite.HC")
    if sha(hc_suite) != tool_report.get("holyc_suite_sha256") or sha(dd_suite) != tool_report.get("doldoc_suite_sha256"):
        fail("Aiwnios suite source hash mismatch")
    hc_suite_text = hc_suite.decode("ascii")
    dd_suite_text = dd_suite.decode("ascii")
    for row in rows:
        if row["domain"] == "holyc" and row["holyc_code"] not in hc_suite_text:
            fail(f"HolyC validation suite omitted {row['id']}")
        if row["domain"] == "doldoc":
            doc_path = VALIDATION / "doldoc_sources" / f"{row['id']}.DD"
            if read_ascii(doc_path).decode("ascii") != row["doldoc_source"]:
                fail(f"DolDoc validation source mismatch for {row['id']}")
            if f'V2Doc/{row["id"]}.DD' not in dd_suite_text:
                fail(f"DolDoc parser suite omitted {row['id']}")
    for domain, marker in (("holyc", "V2_HOLYC_ALL_200_OK"), ("doldoc", "V2_DOLDOC_PARSE_ALL_200_OK")):
        output = read_ascii(VALIDATION / f"{domain}_aiwnios_output.txt").decode("ascii")
        if marker not in output or "ERROR:" in output or "FAIL_V2-" in output:
            fail(f"Aiwnios raw output failed validation for {domain}")

    print("PASS: 1000 unique ASCII records; 200/domain; 600/200/200 fixed family-disjoint splits.")
    print(f"PASS: record and file hashes; {train_bytes} training bytes; math checks; execution of 200 Python programs; cross-split near-duplicate scan (token-set Jaccard < 0.80).")
    print("PASS: Aiwnios compiled/ran 200 HolyC records and DocRead parsed 200 DolDoc records; outputs and tool hashes verified.")
    print("PASS: root-reviewed conditional CC0 basis and user-stated noncompetitive project scope are recorded.")
    print("LIMIT: Aiwnios results do not establish original TempleOS compatibility; DolDoc visual rendering/layout was not checked; generated text may not be unique.")


if __name__ == "__main__":
    main()
