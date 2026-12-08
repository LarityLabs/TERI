from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import torch

from tools.teri_model import inspect_model, pack_checkpoint
from tools.teri_training import TrainingError, load_dataset, run_training


class TeriTrainingTests(unittest.TestCase):
    def setUp(self) -> None:
        # Transition provenance paths are intentionally project-relative; keep tiny
        # fixtures inside the canonical project while the real model/checkpoints
        # remain untouched.
        self.temporary_directory = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.root = Path(self.temporary_directory.name)
        self.train_path = self.root / "train.txt"
        self.validation_path = self.root / "validation.txt"
        self.train_path.write_bytes(b"ABCD EFGH IJKL MNOP QRST UVWX YZ\n" * 8)
        self.validation_path.write_bytes(b"01234567 ABCDEFGH\n" * 6)
        self.manifest_path = self.root / "dataset.json"
        self._write_manifest()
        self.config_path = self.root / "config.json"
        self._write_config()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def _record(self, path: Path, split: str, rights_review: str = "cleared_for_training") -> dict:
        data = path.read_bytes()
        return {
            "path": path.name,
            "split": split,
            "sha256": hashlib.sha256(data).hexdigest(),
            "source_url": "fixture://teri-training-test",
            "author": "TERI synthetic test fixture",
            "license": "TERI-generated-synthetic-test",
            "rights_review": rights_review,
        }

    def _write_manifest(self, *, unresolved: bool = False, duplicate_validation: bool = False) -> None:
        if duplicate_validation:
            self.validation_path.write_bytes(self.train_path.read_bytes())
        validation = self.validation_path
        records = [
            self._record(self.train_path, "train", "pending" if unresolved else "cleared_for_training"),
            self._record(validation, "validation"),
            {
                "path": "withheld/final-eval-never-opened.txt",
                "split": "final_eval",
                "sha256": "ab" * 32,
                "source_url": "fixture://final-evaluation",
                "author": "TERI synthetic test fixture",
                "license": "TERI-generated-synthetic-test",
                "rights_review": "evaluation_only",
            },
        ]
        self.manifest_path.write_text(
            json.dumps({"schema_version": 1, "tokenizer_code": 1, "records": records}, indent=2),
            encoding="utf-8",
        )

    def _write_config(self, **overrides: object) -> None:
        config = {
            "model": {
                "vocab_size": 128,
                "embed_dim": 8,
                "context_len": 8,
                "ff_dim": 12,
                "tokenizer_code": 1,
            },
            "dataset_manifest": "dataset.json",
            "output_checkpoint": "checkpoint.pt",
            "metrics_log": "metrics.jsonl",
            "training": {
                "steps": 2,
                "batch_size": 2,
                "learning_rate": 0.01,
                "weight_decay": 0.0,
                "seed": 77,
                "device": "cpu",
                "checkpoint_interval": 1,
                "evaluation_interval": 1,
                "evaluation_batches": 2,
                "threads": 1,
                "schedule": "cosine",
                "schedule_total_steps": 4,
                "warmup_steps": 1,
            },
        }
        config.update(overrides)
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    def test_random_training_atomic_checkpoint_and_model_export(self) -> None:
        result = run_training(self.config_path)
        checkpoint_path = self.root / "checkpoint.pt"
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["step"], 2)
        self.assertTrue(checkpoint_path.is_file())
        self.assertEqual(result["runtime"]["device"], "cpu")
        self.assertIsInstance(result["last_validation_loss"], float)

        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
        self.assertEqual(checkpoint["format"], "TERITrainingCheckpointV1")
        self.assertEqual(checkpoint["step"], 2)
        self.assertIn("opt", checkpoint)
        self.assertIn("batch_rng", checkpoint)
        self.assertEqual(len(checkpoint["history"]), 2)
        self.assertEqual(checkpoint["dimensions"]["parameter_count"], 2708)

        model_path = self.root / "trained.teri"
        packed = pack_checkpoint(checkpoint_path, model_path, "fp32", tokenizer_code=1)
        self.assertEqual(packed["status"], "verified")
        self.assertEqual(inspect_model(model_path)["parameter_count"], 2708)

    def test_resume_advances_and_preserves_manifest_binding(self) -> None:
        first = run_training(self.config_path)
        self.assertEqual(first["step"], 2)
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["output_checkpoint"] = "resumed.pt"
        config["resume_checkpoint"] = "checkpoint.pt"
        config["metrics_log"] = "resume-metrics.jsonl"
        config["training"]["steps"] = 1
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

        resumed = run_training(self.config_path)
        self.assertEqual(resumed["step"], 3)
        checkpoint = torch.load(self.root / "resumed.pt", map_location="cpu", weights_only=True)
        self.assertEqual(checkpoint["step"], 3)
        self.assertEqual(checkpoint["dataset_manifest_sha256"], first["runtime"]["dataset_manifest_sha256"])

    def test_resume_matches_uninterrupted_run_exactly(self) -> None:
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["output_checkpoint"] = "uninterrupted.pt"
        config["metrics_log"] = "uninterrupted.jsonl"
        config["training"]["steps"] = 3
        config["training"]["checkpoint_interval"] = 3
        config["training"]["evaluation_interval"] = 3
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        uninterrupted = run_training(self.config_path)

        config["output_checkpoint"] = "partial.pt"
        config["metrics_log"] = "partial.jsonl"
        config["training"]["steps"] = 2
        config["training"]["checkpoint_interval"] = 2
        config["training"]["evaluation_interval"] = 2
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        partial = run_training(self.config_path)
        self.assertEqual(partial["step"], 2)

        config["output_checkpoint"] = "resumed-exact.pt"
        config["metrics_log"] = "resumed-exact.jsonl"
        config["resume_checkpoint"] = "partial.pt"
        config["training"]["steps"] = 1
        config["training"]["checkpoint_interval"] = 1
        config["training"]["evaluation_interval"] = 1
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        resumed = run_training(self.config_path)
        self.assertEqual(uninterrupted["step"], 3)
        self.assertEqual(resumed["step"], 3)

        full_checkpoint = torch.load(self.root / "uninterrupted.pt", map_location="cpu", weights_only=True)
        resumed_checkpoint = torch.load(self.root / "resumed-exact.pt", map_location="cpu", weights_only=True)
        for name, expected in full_checkpoint["model"].items():
            self.assertTrue(torch.equal(expected, resumed_checkpoint["model"][name]), name)

    def test_explicit_dataset_transition_binds_parent_and_child_lineage(self) -> None:
        first = run_training(self.config_path)
        parent_checkpoint = self.root / "checkpoint.pt"
        parent_manifest_hash = hashlib.sha256(self.manifest_path.read_bytes()).hexdigest().upper()
        parent_checkpoint_hash = hashlib.sha256(parent_checkpoint.read_bytes()).hexdigest().upper()

        child_train = self.root / "child-train.txt"
        child_validation = self.root / "child-validation.txt"
        child_train.write_bytes(b"child train bytes ABCDEFGH\n" * 8)
        child_validation.write_bytes(b"child validation bytes 01234567\n" * 6)
        child_manifest = self.root / "child-dataset.json"
        child_manifest.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "tokenizer_code": 1,
                    "records": [
                        self._record(child_train, "train"),
                        self._record(child_validation, "validation"),
                        {
                            "path": "withheld/final-eval-never-opened.txt",
                            "split": "final_eval",
                            "sha256": "cd" * 32,
                            "source_url": "fixture://final-evaluation",
                            "author": "TERI synthetic test fixture",
                            "license": "TERI-generated-synthetic-test",
                            "rights_review": "evaluation_only",
                        },
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        evidence = self.root / "transition-evidence.md"
        evidence.write_text("tiny fixture transition evidence\n", encoding="utf-8")
        child_manifest_hash = hashlib.sha256(child_manifest.read_bytes()).hexdigest().upper()
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config.update(
            {
                "dataset_manifest": child_manifest.name,
                "output_checkpoint": "transition-child.pt",
                "resume_checkpoint": parent_checkpoint.name,
                "metrics_log": "transition-metrics.jsonl",
                "dataset_transition": {
                    "enabled": True,
                    "parent_checkpoint_sha256": parent_checkpoint_hash,
                    "parent_dataset_manifest": self.manifest_path.relative_to(Path(__file__).resolve().parents[1]).as_posix(),
                    "parent_dataset_manifest_sha256": parent_manifest_hash,
                    "rationale": "rights-reviewed child fixture replaces the parent fixture",
                    "evidence_path": evidence.relative_to(Path(__file__).resolve().parents[1]).as_posix(),
                },
            }
        )
        config["training"]["steps"] = 1
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

        transitioned = run_training(self.config_path)
        self.assertEqual(transitioned["step"], first["step"] + 1)
        child_checkpoint = torch.load(self.root / "transition-child.pt", map_location="cpu", weights_only=True)
        self.assertEqual(child_checkpoint["dataset_manifest_sha256"], child_manifest_hash)
        lineage = child_checkpoint["dataset_transition"]
        self.assertEqual(lineage["parent_checkpoint_sha256"], parent_checkpoint_hash)
        self.assertEqual(lineage["parent_dataset_manifest_sha256"], parent_manifest_hash)
        self.assertEqual(lineage["child_dataset_manifest_sha256"], child_manifest_hash)
        self.assertEqual(len(child_checkpoint["history"]), 3)
        self.assertEqual(lineage["parent_checkpoint"], parent_checkpoint.relative_to(Path(__file__).resolve().parents[1]).as_posix())
        self.assertEqual(lineage["child_dataset_manifest"], child_manifest.relative_to(Path(__file__).resolve().parents[1]).as_posix())

    def test_dataset_transition_rejects_stale_parent_checkpoint_hash(self) -> None:
        run_training(self.config_path)
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config.update(
            {
                "output_checkpoint": "transition-stale.pt",
                "resume_checkpoint": "checkpoint.pt",
                "dataset_transition": {
                    "enabled": True,
                    "parent_checkpoint_sha256": "00" * 32,
                    "parent_dataset_manifest": self.manifest_path.relative_to(Path(__file__).resolve().parents[1]).as_posix(),
                    "parent_dataset_manifest_sha256": hashlib.sha256(self.manifest_path.read_bytes()).hexdigest(),
                    "rationale": "fixture stale hash rejection",
                    "evidence_path": "transition-evidence.md",
                },
            }
        )
        (self.root / "transition-evidence.md").write_text("evidence\n", encoding="utf-8")
        config["training"]["steps"] = 1
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        with self.assertRaisesRegex(TrainingError, "parent checkpoint SHA-256"):
            run_training(self.config_path)

    def test_dataset_transition_rejects_in_place_output(self) -> None:
        run_training(self.config_path)
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["dataset_transition"] = {
            "enabled": True,
            "parent_checkpoint_sha256": hashlib.sha256((self.root / "checkpoint.pt").read_bytes()).hexdigest(),
            "parent_dataset_manifest": self.manifest_path.relative_to(Path(__file__).resolve().parents[1]).as_posix(),
            "parent_dataset_manifest_sha256": hashlib.sha256(self.manifest_path.read_bytes()).hexdigest(),
            "rationale": "fixture in-place rejection",
            "evidence_path": "transition-evidence.md",
        }
        (self.root / "transition-evidence.md").write_text("evidence\n", encoding="utf-8")
        config["resume_checkpoint"] = "checkpoint.pt"
        config["output_checkpoint"] = "checkpoint.pt"
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        with self.assertRaisesRegex(TrainingError, "distinct output"):
            run_training(self.config_path)

    def test_same_manifest_guard_still_rejects_changed_manifest_without_opt_in(self) -> None:
        run_training(self.config_path)
        self.train_path.write_bytes(b"changed child fixture bytes\n" * 8)
        self._write_manifest()
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config.update(
            {
                "output_checkpoint": "strict-mismatch.pt",
                "resume_checkpoint": "checkpoint.pt",
                "metrics_log": "strict-mismatch.jsonl",
            }
        )
        config["training"]["steps"] = 1
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        with self.assertRaisesRegex(TrainingError, "does not match this run"):
            run_training(self.config_path)

    def test_unapproved_sources_and_exact_duplicate_content_are_rejected(self) -> None:
        self._write_manifest(unresolved=True)
        with self.assertRaisesRegex(TrainingError, "not cleared for training"):
            load_dataset(self.manifest_path, context_len=8)

        self._write_manifest(duplicate_validation=True)
        with self.assertRaisesRegex(TrainingError, "exact duplicate"):
            load_dataset(self.manifest_path, context_len=8)

    def test_current_use_rights_hold_blocks_training_before_reading_payloads(self) -> None:
        self._write_manifest()
        self.train_path.unlink()
        self.validation_path.unlink()
        manifest_hash = hashlib.sha256(self.manifest_path.read_bytes()).hexdigest().upper()
        hold_path = self.root / "CURRENT_USE_HOLD.json"
        hold_path.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "status": "quarantined_pending_review",
                    "reason": "fixture rights hold",
                    "held_manifest_sha256": {"dataset.json": manifest_hash},
                }
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(TrainingError, "current-use rights hold"):
            load_dataset(self.manifest_path, context_len=8)

    def test_source_hash_mismatch_is_rejected(self) -> None:
        self._write_manifest()
        self.train_path.write_bytes(b"changed after manifest creation")
        with self.assertRaisesRegex(TrainingError, "SHA-256 mismatch"):
            load_dataset(self.manifest_path, context_len=8)


if __name__ == "__main__":
    unittest.main()
