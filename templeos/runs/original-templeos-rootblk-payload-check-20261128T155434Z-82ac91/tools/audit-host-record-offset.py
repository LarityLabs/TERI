import hashlib
import json
import struct
from pathlib import Path

block = Path(__file__).resolve().parent.parent / "evidence" / "host-root-block.bin"
data = block.read_bytes()
record_offset = 68
record = data[record_offset:record_offset + 54]
name_length = record[32]
name = record[33:33 + name_length].decode("utf-16-be")
helper_pairs = [(data[record_offset + 34 + 2 * i], data[record_offset + 35 + 2 * i]) for i in range(8)]
correct_pairs = [(data[record_offset + 33 + 2 * i], data[record_offset + 34 + 2 * i]) for i in range(8)]
helper_match = all(hi == 0 and lo == ord(ch) for (hi, lo), ch in zip(helper_pairs, "HELLO.HC"))
correct_match = all(hi == 0 and lo == ord(ch) for (hi, lo), ch in zip(correct_pairs, "HELLO.HC"))
result = {
    "block_size": len(data),
    "block_sha256": hashlib.sha256(data).hexdigest().upper(),
    "record_offset": record_offset,
    "record_length": record[0],
    "name_length": name_length,
    "name_utf16be": name,
    "helper_character_compare_start": record_offset + 34,
    "helper_first_character_bytes": [f"{v:02X}" for v in data[record_offset + 34:record_offset + 36]],
    "helper_character_match": helper_match,
    "correct_character_compare_start": record_offset + 33,
    "correct_first_character_bytes": [f"{v:02X}" for v in data[record_offset + 33:record_offset + 35]],
    "correct_character_match": correct_match,
    "correct_semicolon_bytes": [f"{v:02X}" for v in data[record_offset + 49:record_offset + 51]],
    "correct_version_bytes": [f"{v:02X}" for v in data[record_offset + 51:record_offset + 53]],
    "helper_semicolon_bytes_tested": [f"{v:02X}" for v in data[record_offset + 50:record_offset + 52]],
    "helper_version_bytes_tested": [f"{v:02X}" for v in data[record_offset + 52:record_offset + 54]],
    "extent_little": struct.unpack_from("<I", record, 2)[0],
    "extent_big": struct.unpack_from(">I", record, 6)[0],
    "size_little": struct.unpack_from("<I", record, 10)[0],
    "size_big": struct.unpack_from(">I", record, 14)[0],
}
result["expected_record_checks_pass"] = (
    len(data) == 2048
    and result["block_sha256"] == "86893401FEFBD4C043869905EE004112E06C02485C8CB423880E57DCAE7B8699"
    and result["record_length"] == 54
    and name_length == 20
    and name == "HELLO.HC;1"
    and result["extent_little"] == result["extent_big"] == 25
    and result["size_little"] == result["size_big"] == 25
    and correct_match
    and not helper_match
)
assert result["expected_record_checks_pass"], result
out = Path(__file__).resolve().parent.parent / "evidence" / "corrected-host-record-scan.json"
out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))

