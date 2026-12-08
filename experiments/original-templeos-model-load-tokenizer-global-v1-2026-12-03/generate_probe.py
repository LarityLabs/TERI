from __future__ import annotations
import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'experiments/original-templeos-cleanroom-v2-load-2026-11-29/load-only/TLMTEST.HC'
MODEL = ROOT / 'experiments/cleanroom-v2-2026-11-28/TERI-cleanroom-v2.teri'
OUT = Path(__file__).resolve().parent / 'bundle'
EXPECTED_SOURCE = 'CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E'
EXPECTED_MODEL = 'AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E'
needle = b'I64 TLMTokenizerEncode('
insert = b'I64 TLMTokenizerError=0;\r\n\r\n'
source = SOURCE.read_bytes()
model = MODEL.read_bytes()
sha = lambda b: hashlib.sha256(b).hexdigest().upper()
assert sha(source) == EXPECTED_SOURCE, (sha(source), EXPECTED_SOURCE)
assert sha(model) == EXPECTED_MODEL, (sha(model), EXPECTED_MODEL)
assert source.count(needle) == 1
assert b'I64 TLMTokenizerError=0;' not in source
corrected = source.replace(needle, insert + needle, 1)
OUT.mkdir(parents=True, exist_ok=False)
(OUT / 'TLMTEST.HC').write_bytes(corrected)
(OUT / 'MODEL.TER').write_bytes(model)
manifest = {
    'schema': 'teri-original-templeos-model-loader-source-transform-v1',
    'purpose': 'Test actual clean-room checkpoint loading after the source-only ExeFile2 declaration control.',
    'source_input': str(SOURCE.relative_to(ROOT)).replace('\\', '/'),
    'source_input_bytes': len(source), 'source_input_sha256': sha(source),
    'model_input': str(MODEL.relative_to(ROOT)).replace('\\', '/'),
    'model_input_bytes': len(model), 'model_input_sha256': sha(model),
    'transform': 'Insert exactly I64 TLMTokenizerError=0; followed by CRLF blank line before the single TLMTokenizerEncode definition. No other source or model bytes are changed.',
    'inserted_bytes_hex': insert.hex().upper(),
    'bundle_source_bytes': len(corrected), 'bundle_source_sha256': sha(corrected),
    'staged_model_bytes': len(model), 'staged_model_sha256': sha(model),
    'model_lineage': 'TERI clean-room v2 checkpoint; fresh initialization; no historical TERRY checkpoint inheritance.',
    'limitations': ['This derived input is only a compile/load probe.', 'No final-evaluation data is used.']
}
(OUT / 'source-transform-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
print(json.dumps(manifest, indent=2))

