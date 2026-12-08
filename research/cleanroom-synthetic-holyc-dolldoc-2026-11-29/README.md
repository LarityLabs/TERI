# Clean-room synthetic HolyC and DolDoc tranche

This isolated tranche contains 120 concise original examples authored for this task: 60 HolyC records and 60 DolDoc records. It reads only literals and formulas in `generate_tranche.py`; it does not ingest TempleOS, Aiwnios, CPython, TERRY, third-party, or external source text. Each record identifies `source_file` and `source_symbol` to trace it to its generator family.

Each domain has six families with ten variants each. Four families are assigned to train, one to validation, and one to final evaluation (80/20/20 records overall). The manifest records family assignments, each record hash, generator hash, and complete JSONL hash.

CC0 is intended for this original material. No rights are asserted beyond rights Larity Labs holds in these authored examples. This statement does not apply to any third-party material.

## Validation

Run from the repository root:

```powershell
python research\cleanroom-synthetic-holyc-dolldoc-2026-11-29\generate_tranche.py
python research\cleanroom-synthetic-holyc-dolldoc-2026-11-29\verify_tranche.py
```

The verifier checks record identity and uniqueness, provenance fields, family-disjoint splits, generator and output hashes, HolyC signatures/delimiters and expected arithmetic, and parses/round-trips DolDoc using TERI's limited non-executing `tools/doldoc.py` parser. It does not run Aiwnios or QEMU. Therefore HolyC compile/runtime behavior is unverified; DolDoc visual layout/rendering is unverified; and parser acceptance does not imply full DolDoc compatibility. These are synthetic examples, not evidence of model capability or broad split independence.
