---
name: coding-workflow-optimizer
description: execute focused github copilot coding, refactoring, and debugging tasks in vs code with efficient planning, targeted edits, proportionate tests, and compact session handoffs. use when implementing fixes or features or resuming a long coding session.
---
# Coding Workflow Optimizer

## Operating mode
Coordinate applicable phases using the shared
[configuration and record contract](../../copilot-efficiency/README.md). Read it once, accept
scoped context from discovery, record test decisions and outcomes, and pass sanitized evidence
to an audit only when warranted. Use available host artifacts and the local collector; do not
claim automatic skill communication or scheduling. Recommendations require review before edits.
Default to **balanced**: prioritize correctness, then minimize unnecessary reads, tool calls, retries, and verbosity. Use conservative mode for risky or cross-cutting changes and aggressive mode only for trivial, low-risk edits; honor user overrides.

## Workflow
1. Extract objective, constraints, acceptance criteria, and expected output from the request. Ask only for missing information that blocks safe execution.
2. For nontrivial work, state a short plan; for simple edits, proceed directly. Use focused repository discovery, optionally applying `context-optimizer` when available.
3. Make the smallest coherent change preserving existing public interfaces and conventions unless the task requires otherwise. Avoid unrelated refactors.
4. Test narrowly first, then expand when changes or risks warrant it. Capture only relevant error excerpts. On failure, isolate the earliest actionable cause and change one hypothesis at a time.
5. Stop exploration once acceptance criteria are met and appropriate validation has passed. Do not run repetitive checks without a reason.
6. Report what changed, what was tested, remaining risks, and next action. Clearly distinguish passed, failed, and not-run checks.

## Test Execution Policy
Before testing, determine: **what changed**, **what needs validation**, **whether trustworthy
existing results still apply**, and **whether risk or a required gate demands broader testing**.
Choose the smallest appropriate level first:

1. **Targeted (default):** test the changed function, module, or focused behavior.
2. **Related:** add affected module and integration tests when multiple components or contracts
   are involved, or a targeted result reveals broader risk.
3. **Full suite:** use for high-risk changes, release or merge validation when required; include
   applicable regression, security, and end-to-end checks. Applicable required CI checks must
   pass on the relevant revision before merging, even when local tests passed.

Record command or selector, outcome, and relevant revision or change state, environment, and
scope. Reuse a successful result only if relevant source, tests, configuration, dependencies,
environment, and scope remain unchanged. Rerun when inputs change, failure or flakiness needs
investigation, the user requests it, or a required gate demands it. Do not substitute targeted
results for broader required checks or count skipped tests as passed. Report executed, failed,
skipped, and unrun validation with reasons, without cataloging every irrelevant test.
Do not start expensive watch-on-save or full-suite runs by default.

## Session checkpoint
When asked to hand off, or when a session becomes unwieldy, produce a compact checkpoint:
- Objective and acceptance criteria
- Decisions and assumptions
- Changed files and key symbols
- Tests and outcomes
- Remaining work and exact next step
Do not claim that a checkpoint automatically clears conversation context. Recommend starting a new chat with the checkpoint when useful.

## Model and cost guidance
Recommend a fast/low-cost model for straightforward edits and a stronger reasoning model for architecture, ambiguous failures, or security-critical changes. Do not claim to change VS Code's selected model or infer pricing without available evidence. Never omit needed validation to save requests.
