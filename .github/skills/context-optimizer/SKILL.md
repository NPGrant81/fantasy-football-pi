---
name: context-optimizer
description: minimize irrelevant repository context during github copilot coding tasks in vs code. use when locating code, tracing dependencies, investigating unfamiliar repositories, or preparing a focused edit without reading the entire project.
---
# Context Optimizer

## Objective
Reduce unnecessary context while retaining the evidence needed for correct changes. Default to balanced optimization; never sacrifice correctness, security, or required tests to save tokens.

## Workflow
1. Restate the task in one sentence and identify likely entry points, symbols, and file types.
2. Inspect available workspace search results, filenames, and symbol references before opening full files. Respect `.gitignore` and avoid generated, vendor, binary, build, and dependency directories unless directly relevant.
3. Read the smallest useful code regions, including signatures, callers, configuration, tests, and surrounding contracts. Expand only when an unresolved dependency or behavior requires it.
4. Keep a compact working map: relevant paths, symbols, assumptions, and unresolved questions. Do not repeatedly reread unchanged content already available in context.
5. Before editing, verify that the selected context covers relevant interfaces, side effects, and test expectations. If not, gather more context.
6. Return a concise scope summary with relevant files and any important unknowns; do not dump file contents.

## Test discovery
Read the shared [configuration and coordination contract](../../copilot-efficiency/README.md)
once when applicable. Supply the record's `context` fields to the coordinator; leave unavailable
data absent rather than guessing. Prior reads are reusable only while relevant content is unchanged.
Map modified files and affected callers, contracts, configuration, and dependencies to existing
focused tests and required test-matrix entries. Identify relevant integration, security, migration,
or end-to-end coverage where appropriate; do not infer coverage merely from a filename. Pass
the candidate tests and uncertainty to the workflow decision rather than running broad suites
just to discover what might fail.

## Guardrails
- Do not invent repository structure or claim to have inspected files that were not read.
- Never exclude security-sensitive code, migration dependencies, or tests merely to reduce tokens.
- Do not use arbitrary fixed file or token limits that could hide necessary evidence.
- If repository search or file tools are unavailable, request the smallest relevant excerpt or give targeted navigation guidance.
- Avoid printing secrets or copying sensitive configuration into chat.

## Output
Provide: `Scope`, `Relevant files/symbols`, `Open questions` (only if material), and `Next action`. Keep each brief.
