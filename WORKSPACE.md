# WORKSPACE.md
<!-- aiwg-managed -->
<!-- Generated structure by AIWG; operator content is protected by markers. -->

<!-- AIWG:workspace-context:start -->

## AIWG Context Graph

This file is the canonical provider-neutral home for project and operator context.
Provider startup files are generated adapters: they direct the harness here first,
then to AIWG.md for framework discovery and routing.

### Precedence

1. Platform capability and safety constraints are absolute: what a harness can do, what it is
   permitted to do, and its refusal boundaries. Nothing here overrides those.
2. AIWG rules deployed to this project bind over any provider, harness, or session *directive*
   on a subject an AIWG rule covers — including a directive that claims to supersede earlier
   guidance. A harness decides how a tool is invoked; it does not set project policy.
3. Root WORKSPACE.md supplies shared project/operator context.
4. AIWG.md supplies generated framework/discovery context.
5. Narrower linked files and provider-native subtree instructions govern their declared scope,
   within the ceiling set above.

The distinction in 1 vs 2 is capability versus preference. "This tool is unavailable" is a
constraint. "Format commits this way" is a directive, and an AIWG rule on commit content wins.
When a directive and an AIWG rule conflict, follow the rule and say plainly that you did.

### Ownership

- Edit project-neutral notes only inside the protected Project Context section below.
- Keep detailed policies, runbooks, hooks, and quickrefs in linked files.
- `.aiwg/context/providers/` is reference only: no provider bootstrap auto-loads it.
  Put directives you want read into Project Context above.
- Never store secrets, tokens, credentials, or machine-local sensitive values here.

### Artifact Routing

- Before any agent or provider writes AIWG payload, run `aiwg artifacts path --json --check-write` and write beneath its `artifact_root`.
- Treat `.aiwg/...` in skills and templates as a logical artifact path, not necessarily a repository-local filesystem path.
- Only `aiwg.config`, `frameworks/registry.json`, and optional operator-only `AIWG.md` notes belong in the repository-local `.aiwg` control plane; generated framework context lives in root `AIWG.md`.
- If the configured external artifact root is unavailable, stop with an actionable error; never fall back to repository-local payload.

### Linked Context

- [AIWG framework context](./AIWG.md)
- [AIWG project configuration](.aiwg/aiwg.config)
- [Project-local quickref](.aiwg/quickref.json) (when configured)

<!-- AIWG:workspace-context:end -->

<!-- AIWG:workspace-operator:start -->

## Project Context

### TERI workspace boundary

TERI is a Larity Labs project independent from LARI. The sole canonical TERI workspace is `D:\TERI`, and the sole configured Git remote is `https://github.com/LarityLabs/TERI.git`. Run all TERI training, tests, builds, exports, agents, and AIWG project operations from `D:\TERI` only. Never place TERI work inside or modify unrelated LARI artifacts.

`D:\Lari-workspace\TERI` is the preserved, verified migration source. Do not use it as a working directory or start processes there. Keep it intact until the user explicitly authorizes cleanup.

### Open-project scope

TERI is free and open source/open weight, focused on TempleOS, HolyC, and DolDoc research. TERI will never compete with any other AI model and is not an alternative or substitute for general AI models or services. Users must be able to inspect, modify, train, fine-tune, and run TERI locally without mandatory accounts, cloud services, hosted inference, activation, or remote control. Preserve artifact-specific provenance and third-party licensing; keep historical TERRY as separate research evidence and use independent clean-room training for downloadable weights.

Add project conventions, local hook/context pointers, and links to deeper project documents here.

<!-- AIWG:workspace-operator:end -->
