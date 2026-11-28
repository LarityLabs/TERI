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
        self.temporary_directory = tempfile.TemporaryDirectory()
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

    def test_unapproved_sources_and_exact_duplicate_content_are_rejected(self) -> None:
        self._write_manifest(unresolved=True)
        with self.assertRaisesRegex(TrainingError, "not cleared for training"):
            load_dataset(self.manifest_path, context_len=8)

        self._write_manifest(duplicate_validation=True)
        with self.assertRaisesRegex(TrainingError, "exact duplicate"):
            load_dataset(self.manifest_path, context_len=8)

    def test_source_hash_mismatch_is_rejected(self) -> None:
        self._write_manifest()
        self.train_path.write_bytes(b"changed after manifest creation")
        with self.assertRaisesRegex(TrainingError, "SHA-256 mismatch"):
            load_dataset(self.manifest_path, context_len=8)


if __name__ == "__main__":
    unittest.main()
