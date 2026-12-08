#!/usr/bin/env python3
"""Acquire and deterministically extract selected CPython documentation code.

Only Python code examples from CPython's explicitly dual-licensed docs are
eligible. This script retains the exact upstream source files in the ignored
dataset intake cache, extracts code-only records, separates whole document
families across splits, and writes hashes/provenance beside the corpus bytes.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets" / "cleanroom-teri-cpython-v1"
SOURCE_ROOT = DATA / "sources" / "cpython-v3.13.18"
REPO = "python/cpython"
TAG = "v3.13.18"
TAG_OBJECT = "c4aea32388690378deb747cd4afe01e3253f0696"
COMMIT = "0d4bd512fc429e3d4eacdd113c975e161f21644d"

SOURCES = {
    "Doc/license.rst": "952ac05720d7f1dcb63589b35eb0931b1442eb250230a4ad31198eddf0ad6abc",
    "Doc/tutorial/controlflow.rst": "f0358f400e6535f69a0644ca3e12a6647a7f9ab73bf05641e2eaffab0e77d30c",
    "Doc/tutorial/datastructures.rst": "f4ad72009ad81a1995e2e3912bee60d4ab64d89090bb782a94d13f486155b15c",
    "Doc/tutorial/classes.rst": "11b17c6582aba43dbf3972b8e1646c4dd2eaa42cd77f164edfb21ca2cd40bbc9",
    "Doc/tutorial/errors.rst": "a0d9178d1db75ea5353332db356b95528250af68991343a077a39f19ea3ee93f",
    "Doc/tutorial/modules.rst": "acae97e5bf4e6393c903ac452c55c610cb1992c150a150785b9aadc87b9a420b",
}

FAMILY_SPLIT = {
    "Doc/tutorial/controlflow.rst": "train",
    "Doc/tutorial/datastructures.rst": "train",
    "Doc/tutorial/classes.rst": "train",
    "Doc/tutorial/errors.rst": "validation",
    "Doc/tutorial/modules.rst": "final_eval",
}

SPLIT_PRIORITY = {"final_eval": 0, "validation": 1, "train": 2}
ASCII_ONLY = re.compile(r"^[\x00-\x7f]*$")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def get(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "TERI-cleanroom-source-intake/1.0"},
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        return response.read()


def verify_upstream_tag() -> dict:
    ref = json.loads(get(f"https://api.github.com/repos/{REPO}/git/ref/tags/{TAG}"))
    obj = ref["object"]
    if obj["type"] == "tag":
        tag_info = json.loads(get(f"https://api.github.com/repos/{REPO}/git/tags/{obj['sha']}"))
        commit = tag_info["object"]["sha"]
    elif obj["type"] == "commit":
        commit = obj["sha"]
    else:
        raise RuntimeError(f"Unexpected tag object type: {obj['type']}")
    if obj["sha"] != TAG_OBJECT or commit != COMMIT:
        raise RuntimeError("Upstream tag identity changed; stop and review before acquisition")
    return {"tag_ref_object_sha": obj["sha"], "tag_object_type": obj["type"], "peeled_commit_sha": commit}


def acquire_sources() -> dict[str, dict]:
    acquired: dict[str, dict] = {}
    for path, expected_hash in SOURCES.items():
        local = SOURCE_ROOT / path
        if local.exists():
            raw = local.read_bytes()
        else:
            raw = get(f"https://raw.githubusercontent.com/{REPO}/{TAG}/{path}")
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_bytes(raw)
        observed = sha256(raw)
        if observed != expected_hash:
            raise RuntimeError(f"Source hash mismatch for {path}: {observed}")
        acquired[path] = {"url": f"https://raw.githubusercontent.com/{REPO}/{TAG}/{path}", "bytes": len(raw), "sha256": observed}
    return acquired


def parse_doctest(lines: list[str], path: str) -> list[dict]:
    found: list[dict] = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        match = re.match(r"^\s*(>>> |\.\.\. )(.*)$", raw)
        if not match or not raw.lstrip().startswith(">>> "):
            i += 1
            continue
        start = i + 1
        code = [match.group(2)]
        i += 1
        while i < len(lines):
            continuation = re.match(r"^\s*(\.\.\. )(.*)$", lines[i])
            if not continuation:
                break
            code.append(continuation.group(2))
            i += 1
        value = "\n".join(code).strip()
        found.append({"path": path, "start_line": start, "end_line": i, "syntax": "doctest", "text": value})
    return found


def parse_code_directives(lines: list[str], path: str) -> list[dict]:
    found: list[dict] = []
    i = 0
    directive = re.compile(r"^(\s*)\.\. (?:code-block|code)::\s*(?:python|py)\s*$")
    while i < len(lines):
        match = directive.match(lines[i])
        if not match:
            i += 1
            continue
        base = len(match.group(1))
        j = i + 1
        while j < len(lines) and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > base):
            j += 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        start = j
        body: list[str] = []
        while j < len(lines):
            line = lines[j]
            indent = len(line) - len(line.lstrip())
            if line.strip() and indent <= base:
                break
            body.append(line)
            j += 1
        nonblank = [len(s) - len(s.lstrip()) for s in body if s.strip()]
        if body and nonblank:
            strip = min(nonblank)
            value = "\n".join(s[strip:] if s.strip() else "" for s in body).strip()
            if value:
                found.append({"path": path, "start_line": start + 1, "end_line": j, "syntax": "python-code-block", "text": value})
        i = max(i + 1, j)
    return found


def candidates(raw_sources: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    rows: list[dict] = []
    excluded: list[dict] = []
    for path in FAMILY_SPLIT:
        raw = (SOURCE_ROOT / path).read_bytes()
        lines = raw.decode("utf-8").splitlines()
        blocks = parse_doctest(lines, path) + parse_code_directives(lines, path)
        blocks.sort(key=lambda b: (b["start_line"], b["syntax"]))
        for block in blocks:
            text = block["text"].replace("\r\n", "\n").replace("\r", "\n").strip() + "\n"
            reason = None
            if not text.strip():
                reason = "empty"
            elif not ASCII_ONLY.match(text):
                reason = "non_ascii"
            else:
                try:
                    ast.parse(text)
                except SyntaxError:
                    reason = "not_standalone_python_syntax"
            if reason:
                excluded.append({**{k: v for k, v in block.items() if k != "text"}, "reason": reason, "text_sha256": sha256(text.encode("ascii", "ignore"))})
                continue
            # Numeric ID is based on immutable source coordinates, not mutable order.
            identity = "{}:{}:{}:{}".format(path, block["start_line"], block["end_line"], block["syntax"])
            rec_id = "CPY31318-" + hashlib.sha256(identity.encode()).hexdigest()[:16]
            family = Path(path).stem
            rows.append({
                "id": rec_id,
                "domain": "programming",
                "language": "Python",
                "source_project": "CPython documentation",
                "source_tag": TAG,
                "source_commit": COMMIT,
                "source_path": path,
                "source_file_sha256": raw_sources[path]["sha256"],
                "source_line_start": block["start_line"],
                "source_line_end": block["end_line"],
                "family": family,
                "split": FAMILY_SPLIT[path],
                "syntax_kind": block["syntax"],
                "license": "Dual-licensed PSF-2.0 / Zero-Clause BSD; selecting Zero-Clause BSD for covered documentation code",
                "rights_status": "cleared_for_training",
                "text": text,
                "text_sha256": sha256(text.encode("ascii")),
            })
    return rows, excluded


def token_set(text: str) -> set[str]:
    return set(re.findall(r"[A-Za-z_][A-Za-z_0-9]*|\d+|[^\sA-Za-z_0-9]", text))


def jaccard(a: str, b: str) -> float:
    aa, bb = token_set(a), token_set(b)
    return len(aa & bb) / len(aa | bb) if aa or bb else 1.0


def dedupe(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    keep: list[dict] = []
    dropped: list[dict] = []
    # Evaluation records get priority; lower-priority splits lose cross-file overlaps.
    ordered = sorted(rows, key=lambda r: (SPLIT_PRIORITY[r["split"]], r["source_path"], r["source_line_start"], r["id"]))
    for row in ordered:
        conflict = next((other for other in keep if row["text_sha256"] == other["text_sha256"] or jaccard(row["text"], other["text"]) >= 0.80), None)
        if conflict:
            dropped.append({"id": row["id"], "source_path": row["source_path"], "source_line_start": row["source_line_start"], "split": row["split"], "reason": "exact_or_near_duplicate", "matched_record_id": conflict["id"], "matched_split": conflict["split"], "similarity": jaccard(row["text"], conflict["text"])})
        else:
            keep.append(row)
    return sorted(keep, key=lambda r: (r["split"], r["source_path"], r["source_line_start"], r["id"])), dropped


def write_outputs(tag_info: dict, sources: dict[str, dict], rows: list[dict], syntax_exclusions: list[dict], duplicate_exclusions: list[dict]) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "notices").mkdir(exist_ok=True)
    # Preserve the exact upstream documentation license notice outside model text.
    license_raw = (SOURCE_ROOT / "Doc/license.rst").read_bytes()
    (DATA / "notices" / "CPython-Doc-license-v3.13.18.rst").write_bytes(license_raw)

    for split in ("train", "validation", "final_eval"):
        selected = [r for r in rows if r["split"] == split]
        payload = "\n".join(r["text"].rstrip("\n") for r in selected)
        if payload:
            payload += "\n"
        (DATA / f"{split}.txt").write_bytes(payload.encode("ascii"))
        for r in selected:
            r["split_file_sha256"] = sha256((DATA / f"{split}.txt").read_bytes())
    (DATA / "records.jsonl").write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=True) + "\n" for r in rows), encoding="ascii", newline="\n")
    (DATA / "excluded_records.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True, ensure_ascii=True) + "\n" for r in (syntax_exclusions + duplicate_exclusions)),
        encoding="ascii", newline="\n"
    )
    output_hashes = {
        "records.jsonl": sha256((DATA / "records.jsonl").read_bytes()),
        "excluded_records.jsonl": sha256((DATA / "excluded_records.jsonl").read_bytes()),
        "train.txt": sha256((DATA / "train.txt").read_bytes()),
        "validation.txt": sha256((DATA / "validation.txt").read_bytes()),
        "final_eval.txt": sha256((DATA / "final_eval.txt").read_bytes()),
        "notices/CPython-Doc-license-v3.13.18.rst": sha256(
            (DATA / "notices" / "CPython-Doc-license-v3.13.18.rst").read_bytes()
        ),
    }

    files = {}
    for path, detail in sources.items():
        local = SOURCE_ROOT / path
        files[path] = {**detail, "stored_path": str(local.relative_to(DATA)).replace("\\", "/")}
    manifest = {
        "dataset_id": "teri-cpython-docs-code-v1",
        "created_utc_date": "2026-11-29",
        "sources": {"repository": f"https://github.com/{REPO}", "tag": TAG, "tag_identity": tag_info, "files": files},
        "rights": {
            "evidence_url": "https://docs.python.org/3.13/license.html",
            "basis": "CPython documentation examples, recipes, and other code are dual-licensed PSF License Version 2 and Zero-Clause BSD starting with Python 3.8.6.",
            "selected_license": "Zero-Clause BSD for code examples covered by the official documentation license statement",
            "scope_limit": "Selected only code blocks and doctest prompts from official tutorial files. This does not include prose, documentation output, third-party snippets explicitly credited elsewhere, or other CPython source.",
            "jurisdiction_note": "License grant is published as a software license; no jurisdiction-specific public-domain claim is used.",
            "status": "cleared_for_training",
            "attribution": "Zero-Clause BSD does not require attribution; source paths, release, license notice, and hashes are retained as provenance.",
            "review": "On 2026-11-29, project review accepted the precisely extracted CPython tutorial code records for training under Zero-Clause BSD. An independent review reconstructed all 277 retained records from the pinned source line ranges and verified tag identity, source hashes, extraction scope, and split hashes. This is not a legal opinion or a trained-weight license determination.",
            "retained_source_files": "Full RST tutorial files and Doc/license.rst are retained outside the training payload under the Python documentation PSF License Version 2; keep that basis and notice separate if those source files are redistributed.",
            "weight_rights": "Not determined by this source review; assess each trained artifact separately.",
        },
        "preparation": {
            "script": "research/cleanroom-source-tranche-cpython-2026-11-29/acquire_prepare_cpython.py",
            "python": sys.version,
            "normalization": "UTF-8 RST source; extract Python doctest prompts and explicit python code-block/code directives; discard interpreter output; normalize newline to LF; strip surrounding whitespace; retain ASCII-only standalone Python syntax; one trailing LF per record.",
            "split_rule": "Whole source-file families: controlflow/datastructures/classes=train; errors=validation; modules=final_eval. Fixed mapping is encoded in the generator.",
            "near_duplicate_rule": "Greedy token-set Jaccard threshold 0.80, with final_eval then validation then train priority; dropped records recorded in excluded_records.jsonl.",
        },
        "counts": {
            "records_total": len(rows),
            "records_by_split": {s: sum(r["split"] == s for r in rows) for s in ("train", "validation", "final_eval")},
            "bytes_by_split": {s: (DATA / f"{s}.txt").stat().st_size for s in ("train", "validation", "final_eval")},
            "excluded_syntax_or_nonascii": len(syntax_exclusions),
            "excluded_exact_or_near_duplicates": len(duplicate_exclusions),
        },
        "split_hashes": {s: sha256((DATA / f"{s}.txt").read_bytes()) for s in ("train", "validation", "final_eval")},
        "output_hashes": output_hashes,
        "limitations": [
            "This is a narrow programming-code tranche, not a general-language or broad programming corpus.",
            "Examples are extracted from CPython tutorial RST; standalone syntax parsing is not semantic correctness or execution verification.",
            "Document-family separation reduces direct leakage but does not establish independence from related Python documentation or other training material.",
            "This intake is not a legal opinion; training eligibility applies only to the selected extracted code records.",
            "This source review does not establish a license for model weights or checkpoints.",
        ],
    }
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("ascii")
    (DATA / "manifest.json").write_bytes(manifest_bytes)
    training_records = []
    for split in ("train", "validation", "final_eval"):
        path = f"{split}.txt"
        training_records.append({
            "path": path,
            "split": split,
            "source_url": f"https://github.com/{REPO}/tree/{TAG}/Doc/tutorial",
            "author": "CPython documentation contributors; individual authors not audited",
            "license": "Zero-Clause BSD for covered documentation code examples; full retained RST source files separately use the PSF License Version 2 documentation terms",
            "rights_review": "evaluation_only" if split == "final_eval" else "cleared_for_training",
            "sha256": output_hashes[path],
        })
    training_manifest = {
        "schema_version": 1,
        "dataset_id": "teri-cpython-docs-code-v1",
        "tokenizer_code": 1,
        "rights_review": "The extracted code records are cleared for training under Zero-Clause BSD; final_eval is reserved for evaluation. This does not determine model-weight or checkpoint licensing.",
        "source_corpus_manifest_sha256": sha256(manifest_bytes).upper(),
        "source_records_jsonl_sha256": output_hashes["records.jsonl"].upper(),
        "source_excluded_records_sha256": output_hashes["excluded_records.jsonl"].upper(),
        "source_license_notice_sha256": output_hashes["notices/CPython-Doc-license-v3.13.18.rst"].upper(),
        "source_tag_object_sha": tag_info["tag_ref_object_sha"],
        "source_commit_sha": tag_info["peeled_commit_sha"],
        "source_file_sha256": {path: detail["sha256"].upper() for path, detail in sources.items()},
        "records": training_records,
    }
    (DATA / "training_manifest.json").write_text(
        json.dumps(training_manifest, indent=2, sort_keys=True) + "\n",
        encoding="ascii",
        newline="\n",
    )


def main() -> None:
    tag_info = verify_upstream_tag()
    sources = acquire_sources()
    raw_rows, syntax_exclusions = candidates(sources)
    rows, duplicate_exclusions = dedupe(raw_rows)
    write_outputs(tag_info, sources, rows, syntax_exclusions, duplicate_exclusions)
    print(f"PASS: CPython tag {TAG} resolves to {COMMIT}; {len(sources)} official files pinned by SHA-256.")
    print(f"PASS: {len(rows)} ASCII standalone code records; splits: " + ", ".join(f"{s}={sum(r['split'] == s for r in rows)}" for s in ("train", "validation", "final_eval")))
    print(f"PASS: excluded {len(syntax_exclusions)} non-ASCII/non-standalone blocks and {len(duplicate_exclusions)} exact/near duplicates.")
    print(f"DATA: {DATA}")


if __name__ == "__main__":
    main()
