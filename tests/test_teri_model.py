from __future__ import annotations

import struct
import tempfile
import unittest
from pathlib import Path

import torch

from tools.teri_model import (
    HEADER_SIZE,
    MAGIC,
    ModelFormatError,
    TENSOR_ORDER,
    inspect_model,
    pack_checkpoint,
    parameter_count,
    verify_model,
)


class TeriModelFormatTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.checkpoint_path = self.root / "checkpoint.pt"
        self.model_path = self.root / "model.teri"
        self._write_checkpoint()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def _state(self, invalid_output_bias: bool = False) -> dict[str, torch.Tensor]:
        shapes = {
            "e": (5, 4),
            "pos": (3, 4),
            "q.weight": (4, 4),
            "k.weight": (4, 4),
            "v.weight": (4, 4),
            "o.weight": (4, 4),
            "f.weight": (6, 4),
            "f.bias": (6,),
            "g.weight": (4, 6),
            "g.bias": (4,),
            "out.weight": (5, 4),
            "out.bias": (4,) if invalid_output_bias else (5,),
        }
        state = {}
        for index, (name, shape) in enumerate(shapes.items()):
            count = 1
            for dimension in shape:
                count *= dimension
            values = torch.arange(count, dtype=torch.float32).reshape(shape)
            state[name] = (values + index) / 100.0
        return state

    def _write_checkpoint(self, invalid_output_bias: bool = False) -> None:
        torch.save(
            {"step": 5, "model": self._state(invalid_output_bias)},
            self.checkpoint_path,
        )

    def _packed_bytes(self) -> bytearray:
        pack_checkpoint(self.checkpoint_path, self.model_path, "fp32")
        return bytearray(self.model_path.read_bytes())

    def test_baseline_parameter_formula(self) -> None:
        self.assertEqual(parameter_count(128, 128, 64, 256), 172544)

    def test_fp32_round_trip_and_header_fields(self) -> None:
        result = pack_checkpoint(self.checkpoint_path, self.model_path, "fp32")
        metadata = inspect_model(self.model_path)
        verified = verify_model(self.model_path, self.checkpoint_path)

        self.assertEqual(result["status"], "verified")
        self.assertEqual(verified["status"], "verified")
        self.assertEqual(metadata["header_bytes"], HEADER_SIZE)
        self.assertEqual(metadata["dtype"], "fp32")
        self.assertEqual(metadata["architecture_code"], 1)
        self.assertEqual(metadata["tokenizer_code"], 0)
        self.assertEqual(metadata["parameter_count"], 179)
        self.assertEqual(metadata["payload_bytes"], 179 * 4)
        self.assertEqual(self.model_path.stat().st_size, HEADER_SIZE + 179 * 4)

        header = self.model_path.read_bytes()[:HEADER_SIZE]
        magic, version, header_size, dtype_code = struct.unpack_from("<8sHHB", header)
        self.assertEqual(magic, MAGIC)
        self.assertEqual(version, 1)
        self.assertEqual(header_size, 80)
        self.assertEqual(dtype_code, 1)
        self.assertEqual(header[13:16], b"\x01\0\0")

        tensors = self._state()
        ordered_values = []
        for name in TENSOR_ORDER:
            ordered_values.extend(tensors[name].reshape(-1).tolist())
        expected_payload = struct.pack(f"<{len(ordered_values)}f", *ordered_values)
        self.assertEqual(self.model_path.read_bytes()[HEADER_SIZE:], expected_payload)

    def test_fp64_round_trip(self) -> None:
        pack_checkpoint(self.checkpoint_path, self.model_path, "fp64")
        metadata = inspect_model(self.model_path)
        verified = verify_model(self.model_path, self.checkpoint_path)
        self.assertEqual(metadata["dtype"], "fp64")
        self.assertEqual(metadata["payload_bytes"], 179 * 8)
        self.assertEqual(verified["status"], "verified")

    def test_truncated_payload_is_rejected(self) -> None:
        model_bytes = self._packed_bytes()
        self.model_path.write_bytes(model_bytes[:-1])
        with self.assertRaises(ModelFormatError):
            inspect_model(self.model_path)

    def test_same_size_payload_bit_flip_is_rejected(self) -> None:
        model_bytes = self._packed_bytes()
        model_bytes[-1] ^= 0x01
        self.model_path.write_bytes(model_bytes)
        self.assertEqual(self.model_path.stat().st_size, len(model_bytes))
        with self.assertRaisesRegex(ModelFormatError, "SHA-256"):
            inspect_model(self.model_path)

    def test_invalid_header_fields_are_rejected(self) -> None:
        mutations = (
            (0, b"BROKEN!!", "magic"),
            (8, struct.pack("<H", 2), "version"),
            (10, struct.pack("<H", 79), "Header size"),
            (13, b"\x02", "architecture code"),
            (14, b"\x02", "tokenizer code"),
            (15, b"\x01", "Reserved"),
        )
        valid = self._packed_bytes()
        for offset, replacement, message in mutations:
            with self.subTest(message=message):
                model_bytes = bytearray(valid)
                model_bytes[offset : offset + len(replacement)] = replacement
                self.model_path.write_bytes(model_bytes)
                with self.assertRaisesRegex(ModelFormatError, message):
                    inspect_model(self.model_path)

    def test_ascii128_tokenizer_metadata_round_trip(self) -> None:
        state = self._state()
        state["e"] = torch.zeros((128, 4), dtype=torch.float32)
        state["out.weight"] = torch.zeros((128, 4), dtype=torch.float32)
        state["out.bias"] = torch.zeros(128, dtype=torch.float32)
        torch.save({"step": 5, "model": state}, self.checkpoint_path)
        pack_checkpoint(self.checkpoint_path, self.model_path, "fp32", tokenizer_code=1)
        metadata = inspect_model(self.model_path)
        self.assertEqual(metadata["tokenizer_code"], 1)
        self.assertEqual(metadata["tokenizer"], "ascii128-nonascii-to-question-mark-v1")

    def test_ascii128_tokenizer_rejects_wrong_vocabulary(self) -> None:
        with self.assertRaisesRegex(ModelFormatError, "128-token vocabulary"):
            pack_checkpoint(self.checkpoint_path, self.model_path, "fp32", tokenizer_code=1)

    def test_invalid_dimensions_and_parameter_count_are_rejected(self) -> None:
        valid = self._packed_bytes()
        cases = (
            (16, struct.pack("<I", 0), "positive u32"),
            (32, struct.pack("<Q", 180), "parameter count"),
        )
        for offset, replacement, message in cases:
            with self.subTest(message=message):
                model_bytes = bytearray(valid)
                model_bytes[offset : offset + len(replacement)] = replacement
                self.model_path.write_bytes(model_bytes)
                with self.assertRaisesRegex(ModelFormatError, message):
                    inspect_model(self.model_path)

    def test_invalid_dtype_code_is_rejected(self) -> None:
        model_bytes = self._packed_bytes()
        model_bytes[12] = 3
        self.model_path.write_bytes(model_bytes)
        with self.assertRaisesRegex(ModelFormatError, "dtype code"):
            inspect_model(self.model_path)

    def test_extra_trailing_byte_is_rejected(self) -> None:
        model_bytes = self._packed_bytes() + b"\0"
        self.model_path.write_bytes(model_bytes)
        with self.assertRaisesRegex(ModelFormatError, "exactly"):
            inspect_model(self.model_path)

    def test_checkpoint_shape_mismatch_is_rejected(self) -> None:
        self._write_checkpoint(invalid_output_bias=True)
        with self.assertRaisesRegex(ModelFormatError, "out.bias.*shape"):
            pack_checkpoint(self.checkpoint_path, self.model_path, "fp32")

    def test_existing_output_requires_force_to_replace(self) -> None:
        pack_checkpoint(self.checkpoint_path, self.model_path, "fp32")
        original = self.model_path.read_bytes()
        with self.assertRaises(FileExistsError):
            pack_checkpoint(self.checkpoint_path, self.model_path, "fp64")
        self.assertEqual(self.model_path.read_bytes(), original)
        pack_checkpoint(self.checkpoint_path, self.model_path, "fp64", overwrite=True)
        self.assertEqual(inspect_model(self.model_path)["dtype"], "fp64")


if __name__ == "__main__":
    unittest.main()
