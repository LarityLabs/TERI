# ADR-0001: Keep executable-knowledge research isolated

- **Date:** 2026-12-03
- **Status:** Accepted for experimental research; no production integration approved
- **Scope:** `.` only

## Context

TERI is investigating whether a small TempleOS/HolyC system can combine neural computation with typed executable knowledge. A bounded HolyC pilot induced two integer procedures from TERI-authored synthetic examples, emitted keyed records as HolyC source, and reloaded them in a separate Aiwnios process. Held-out execution, exact-key ablations, retention of the other record, and unknown-key rejection passed.

## Decision

Keep executable procedure synthesis, lookup, persistence, and incremental learning in a separate experimental subsystem. Keep the architecture-1 model, its checkpoints, and the versioned architecture-family API unchanged. Treat each procedure record as experimental state with explicit origin, type, key, evidence, and reversible update history before considering integration.

The prototype establishes bounded symbolic synthesis under Aiwnios only. It does not establish neural learning, autonomous capability acquisition, safe general-purpose execution, durable native persistence, or compatibility with original TempleOS. Future experiments require held-out tasks, cold reload, exact-record ablation, negative cases, and rollback evidence.

## Consequences

- No production model or runtime dispatch changes follow from this pilot.
- Native HolyC persistence and original TempleOS execution remain open research gates.
- LARI findings may inform hypotheses, but TERI implementation and runtime stay independent; no LARI source or runtime code is imported.
- The structured-model robustness follow-up completed and did not pass its speed gate; architecture-1 remains the established control. See ADR-0002 for the decision record.

## Evidence

See `experiments/holyc-executable-knowledge-pilot-2026-12-03/REPORT.md`, `learned_record.json`, and `Learn.HC`.
