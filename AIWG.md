# AIWG.md
<!-- aiwg-managed -->
<!-- Generated framework context. Project/operator context belongs in WORKSPACE.md. -->

<!-- AIWG-PARALLELISM-CAP:START -->
## Parallelism Cap

This project caps parallel agent fan-out (#1359):

- **max_parallel_subagents**: 4 (provider default for claude)
- **max_parallel_ralph_loops**: 2 (provider default for claude)
- **max_parallel_mc_missions**: 4 (provider default for claude)

*Rationale*: Provider default for claude — adjust via 'aiwg config set --project parallelism.max_parallel_subagents N'

Delegation policy and model-worker selection: `aiwg show rule subagent-scoping`.
After changing project parallelism with `aiwg config set/reset --project`, follow the emitted provider-specific regeneration commands and run `aiwg workspace-context doctor`.

**Provider behavior (claude)**: native custom subagents can select the deployed model-worker wrapper. Verify the resolved model when provider or account policy may substitute it. Tier enforcement (generated wrapper defaults): pinned; effort: pinned via effort (high/medium/low by wrapper). Use AIWG wrappers or an explicit invocation model. Unpinned general-purpose agents inherit; CLAUDE_CODE_SUBAGENT_MODEL supplies a fallback and CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1 can override pins. Explicit operator pins are preserved where supported. This is not a live resolved-model audit; provider/account policy may substitute models.

**Direct worker dispatch**: off (`parallelism.worker_dispatch`). Do not assume other worker CLIs are unavailable — detect them yourself and offer `aiwg config set --project parallelism.worker_dispatch true` to the user if it would help.

<!-- AIWG-PARALLELISM-CAP:END -->

<!-- aiwg-context-finalization:START -->
## Context Finalization

This section is synthesized after template emission from the current workspace state. Preserve operator-authored content outside AIWG-managed blocks; rerun `aiwg regenerate` to refresh this section after provider, framework, or MCP wiring changes.

### Workspace Snapshot

- Configured providers: claude
- Installed frameworks/addons: none recorded
- Recorded deployments: none recorded
- Generated framework context: `AIWG.md`

### Capability Routing

Routing authority: `aiwg show rule skill-discovery` (kernel); capability phrases: `aiwg show skill aiwg-utils-quickref`.

### Engagement Verification

When a user asks whether AIWG is active or engaged in this project, run or read `aiwg status --probe --json` and report the result plainly: engaged state, project root, deployed provider files, installed frameworks/addons, and the next action from the probe. Do not add AIWG attribution, signatures, generated-by text, or passive footers to user files, commits, PRs, comments, code headers, or docs.

### Tracker Authority Protocol

- Source of truth: [.aiwg/aiwg.config](./.aiwg/aiwg.config)
- Internal/canonical tracker: `origin` (`https://github.com/LarityLabs/TERI.git`)
- Customer issue tracker: not configured
- Primary repo remote: `origin`; CI remote: `origin`
- Secondary/mirror remotes: none configured
- Issue storage mode: not configured

Tracker access order for issue, PR, release, and CI-sensitive tracker operations:
1. MCP/app tools for the configured tracker.
2. Tracker HTTP API with configured credentials.
3. Tracker CLI for the configured tracker, after confirming authentication.
4. Stop and report a blocker.

- Project config decides tracker authority; installed/authenticated CLIs do not.
- Route internal engineering, delivery, and CI-sensitive issue work to the internal tracker.
- Route customer acknowledgements, follow-up, and closure to the customer tracker when configured.
- Git SSH remote access is repository sync, not issue-tracker API access.
- Do not file on mirror or secondary remotes just because their CLI is authenticated.
- Treat an unauthenticated tracker CLI as one failed access path, then continue probing MCP/app/API before blocking.

### Source Model

- Root `AIWG.md` is the single generated framework context loaded through provider startup hooks.
- Optional `.aiwg/AIWG.md` contains only operator-authored notes, folded into root AIWG.md on regenerate.
- Edit WORKSPACE.md Project Context for project conventions; edit .aiwg/AIWG.md only for optional framework notes, then run `aiwg regenerate`.
- `AGENTS.md`, `CLAUDE.md`, `WARP.md`, `.hermes.md`, and `.github/copilot-instructions.md` are provider-facing bridges.
<!-- aiwg-context-finalization:END -->
