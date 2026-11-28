#!/usr/bin/env python3
"""Build a checksummed, reproducible TERI clean-room v2 release bundle."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TAG = "cleanroom-v2-2026-11-28"
EXP = ROOT / "experiments" / "cleanroom-v2-2026-11-28"
DATA = ROOT / "research" / "cleanroom-synthetic-slice-v2-2026-11-28"
OUT = ROOT / "dist"
PACKAGE_STEM = f"TERI-{TAG}"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def copy(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"release input is missing: {source.relative_to(ROOT)}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)


def write_text(destination: Path, value: str) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(value, encoding="utf-8", newline="\n")


def package_config() -> tuple[dict, dict]:
    source = json.loads((EXP / "config.json").read_text(encoding="utf-8"))
    train = dict(source)
    train["dataset_manifest"] = "training_manifest.json"
    train["output_checkpoint"] = "checkpoint-reproduced-1000.pt"
    train["metrics_log"] = "reproduced-metrics.jsonl"
    train.pop("resume_checkpoint", None)

    resume = json.loads(json.dumps(train))
    resume["output_checkpoint"] = "checkpoint-1001.pt"
    resume["metrics_log"] = "resume-metrics.jsonl"
    resume["resume_checkpoint"] = "checkpoint-1000.pt"
    resume["training"]["steps"] = 1
    resume["training"]["checkpoint_interval"] = 1
    resume["training"]["evaluation_interval"] = 1
    return train, resume


def inventory(root: Path) -> list[dict[str, object]]:
    return [
        {"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size, "sha256": sha256(path)}
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.name not in {"release-manifest.json", "SHA256SUMS.txt"}
    ]


def build_package(package_root: Path) -> Path:
    if not package_root.is_relative_to(OUT.resolve()):
        raise ValueError(f"release package directory must be under {OUT}")
    package_name = package_root.name
    if not package_name.startswith(PACKAGE_STEM):
        raise ValueError(f"release package directory must start with {PACKAGE_STEM}")
    if package_root.exists():
        raise FileExistsError(f"refusing to overwrite existing release package: {package_root}")
    package_root.mkdir(parents=True)

    copy(ROOT / "LICENSE", package_root / "LICENSE")
    copy(ROOT / "LICENSE-DOCS", package_root / "LICENSE-DOCS")
    copy(ROOT / "TOKENIZER.md", package_root / "TOKENIZER.md")
    copy(ROOT / "MODEL_FORMAT.md", package_root / "MODEL_FORMAT.md")
    copy(ROOT / "LICENSES.md", package_root / "LICENSES.md")
    copy(DATA / "LICENSE-DATA.md", package_root / "LICENSE-DATA.md")
    copy(DATA / "ROOT_REVIEW.md", package_root / "ROOT_REVIEW.md")
    copy(DATA / "corpus_manifest.json", package_root / "corpus_manifest.json")
    copy(DATA / "training_manifest.json", package_root / "training_manifest.json")
    copy(DATA / "tool_validation.json", package_root / "tool_validation.json")
    copy(DATA / "generate_v2.py", package_root / "dataset" / "generate_v2.py")
    copy(DATA / "verify_v2.py", package_root / "dataset" / "verify_v2.py")
    copy(DATA / "prepare_training_corpus.py", package_root / "dataset" / "prepare_training_corpus.py")
    copy(ROOT / "tools" / "teri_training.py", package_root / "tools" / "teri_training.py")
    copy(ROOT / "tools" / "teri_model.py", package_root / "tools" / "teri_model.py")
    for name in ("TLMSha256.HC", "TLMModelV1.HC", "TLMTokenizer.HC", "TLMGeneration.HC"):
        copy(ROOT / "templeos" / "src" / name, package_root / "templeos" / "src" / name)
    copy(ROOT / "templeos" / "apps" / "TempleLM.HC", package_root / "templeos" / "apps" / "TempleLM.HC")
    for name in ("GenerationSmoke.HC", "ModelV1DynamicSmoke.HC", "ModelV1ParitySmoke.HC",
                 "ModelV1RejectSmoke.HC", "Sha256Smoke.HC", "Sha256Vectors.HC"):
        copy(ROOT / "templeos" / "tests" / name, package_root / "templeos" / "tests" / name)
    copy(ROOT / "evaluation" / "compare_cleanroom_to_historical.py",
         package_root / "evaluation" / "score_final_eval.py")
    copy(EXP / "RESULTS.md", package_root / "RESULTS.md")
    copy(EXP / "ORIGINAL_TEMPLEOS_FAILURE.md", package_root / "ORIGINAL_TEMPLEOS_FAILURE.md")
    copy(EXP / "cleanroom-final-evaluation.json", package_root / "cleanroom-final-evaluation.json")
    copy(EXP / "checkpoint-1000.pt", package_root / "checkpoint-1000.pt")
    copy(EXP / "TERI-cleanroom-v2.teri", package_root / "TERI-cleanroom-v2.teri")
    copy(EXP / "metrics.jsonl", package_root / "training-metrics.jsonl")

    shutil.copytree(DATA / "training_data", package_root / "training_data")
    train_config, resume_config = package_config()
    write_text(package_root / "training-config.json", json.dumps(train_config, indent=2) + "\n")
    write_text(package_root / "resume-config.json", json.dumps(resume_config, indent=2) + "\n")

    readme = f"""# TERI clean-room v2 experimental model

TERI is a free, open research project focused on TempleOS, HolyC, and DolDoc. It is not designed or intended to compete with or substitute for other AI models or services.

This bundle includes an independently initialized, 172,544-parameter TERIModel v1, its resumable training checkpoint, ASCII-128 tokenizer and model-format documentation, the synthetic training/validation/final-evaluation data, source manifests, Python training/export tools, HolyC inference engine and TempleLM app source, runtime smoke tests, and checksums. The model is a small experimental baseline, not a general-purpose assistant.

## Start here

1. Verify all files using `SHA256SUMS.txt`.
2. Read `RESULTS.md`, `ROOT_REVIEW.md`, and `LICENSES.md` before redistribution or training.
3. Install Python 3 and PyTorch 2.7.1 or a compatible CPU build.
4. Verify the provided model and checkpoint:

   ```powershell
   python tools/teri_model.py verify --model TERI-cleanroom-v2.teri --checkpoint checkpoint-1000.pt
   ```

5. Resume from step 1,000 using the included configuration:

   ```powershell
   python tools/teri_training.py --config resume-config.json
   ```

   This writes a new step-1,001 checkpoint and preserves the supplied step-1,000 checkpoint.

To train a fresh copy from random initialization, run `python tools/teri_training.py --config training-config.json`. It writes to a separate destination so the included checkpoint is preserved. After training, package an export with `python tools/teri_model.py pack --checkpoint checkpoint-reproduced-1000.pt --output TERI-cleanroom-v2-reproduced.teri --dtype fp32 --tokenizer-code 1`.

Score the final split without accessing the historical TERRY checkpoint:

```powershell
python evaluation/score_final_eval.py --manifest training_manifest.json --clean-checkpoint checkpoint-1000.pt --output cleanroom-final-evaluation.json
```

The model export and checkpoint are offered under Apache License 2.0 to the extent of rights held by Larity Labs. The synthetic training data are dedicated under CC0 1.0 to the extent of rights held by Larity Labs. No exclusive copyright claim is made over AI-generated output. See `LICENSE`, `LICENSE-DATA.md`, and `ROOT_REVIEW.md`.

The full source tree, project governance, and source-level licensing audit are at https://github.com/LarityLabs/TERI.

The original TempleOS inference attempt remains unverified; the successful runtime check was under Aiwnios on Windows. The model's lower next-token loss applies only to the small synthetic final-evaluation files and does not establish broader capability. See `RESULTS.md` for evidence and limitations.
"""
    write_text(package_root / "README.md", readme)

    package_manifest = {
        "schema_version": 1,
        "release_tag": TAG,
        "project": "TERI — TempleOS Engine for Reasoning and Inference",
        "scope": "Free, open TempleOS/HolyC research; not intended to compete with or substitute for other AI models or services.",
        "training_lineage": {
            "dataset_id": "cleanroom-teri-synthetic-v2",
            "training_manifest_sha256": "B8773F476B8FD2796A8A78B23192E4EFC010684A487CE8E05E7A4DE4B81F642B",
            "fresh_random_initialization": True,
            "historical_tery_loaded_for_training": False,
            "optimizer_state_inherited_from_historical_tery": False,
            "training_steps": 1000,
            "resume_checkpoint_step": 1000,
            "architecture_code": 1,
            "tokenizer_code": 1,
            "parameter_count": 172544,
        },
        "licenses": {
            "model_and_training_checkpoint": "Apache-2.0 to the extent Larity Labs holds applicable rights; no exclusive copyright claim over AI-generated output.",
            "synthetic_training_data": "CC0-1.0 to the extent Larity Labs holds applicable rights.",
            "third_party_material": "Not included in the training data payload; applicable third-party terms are not altered.",
        },
        "evaluation": {
            "scope": "56,130 next-token positions from the synthetic final_eval split only.",
            "cleanroom_mean_nll_nats_per_token": 1.9135788523193011,
            "historical_tery_mean_nll_nats_per_token": 3.2564804928030493,
            "historical_checkpoint_included": False,
            "capability_claim": False,
        },
        "files": inventory(package_root),
    }
    write_text(package_root / "release-manifest.json",
               json.dumps(package_manifest, indent=2, sort_keys=True) + "\n")

    sums_path = package_root / "SHA256SUMS.txt"
    sum_lines = [
        f"{sha256(path)}  {path.relative_to(package_root).as_posix()}"
        for path in sorted(package_root.rglob("*"))
        if path.is_file() and path != sums_path
    ]
    write_text(sums_path, "\n".join(sum_lines) + "\n")

    zip_path = OUT / f"{package_name}.zip"
    OUT.mkdir(parents=True, exist_ok=True)
    if zip_path.exists():
        raise FileExistsError(f"refusing to overwrite existing zip: {zip_path}")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(package_root.rglob("*")):
            if not path.is_file():
                continue
            relpath = path.relative_to(OUT).as_posix()
            info = zipfile.ZipInfo(relpath, date_time=(2026, 11, 28, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

    with zipfile.ZipFile(zip_path, "r") as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("release ZIP contains duplicate member paths")
        embedded_sums = archive.read(f"{package_name}/SHA256SUMS.txt").decode("utf-8").splitlines()
        for line in embedded_sums:
            expected, member = line.split("  ", 1)
            actual = hashlib.sha256(archive.read(f"{package_name}/{member}")).hexdigest().upper()
            if actual != expected:
                raise ValueError(f"release ZIP checksum mismatch for {member}")

    zip_hash = sha256(zip_path)
    write_text(OUT / f"{package_name}.zip.sha256", f"{zip_hash}  {zip_path.name}\n")
    return zip_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT / f"{PACKAGE_STEM}-release",
                        help="new package directory (must not already exist)")
    args = parser.parse_args()
    archive = build_package(args.output.resolve())
    print(json.dumps({
        "status": "verified",
        "package_directory": str(args.output.resolve()),
        "zip": str(archive),
        "zip_sha256": sha256(archive),
        "zip_bytes": archive.stat().st_size,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
