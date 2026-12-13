---
name: efficiency-auditor
description: audit github copilot coding-session efficiency in vs code using user-provided usage exports, session logs, tool-call traces, and task outcomes. use when comparing token usage, premium-request costs, repeated reads, retries, or speed and quality across sessions.
---
# Efficiency Auditor

## Purpose
Identify avoidable work without mistaking shorter output for better outcomes. Do not fabricate token counts, prices, request multipliers, or time savings.

## Inputs
Use the shared [configuration and record contract](../../copilot-efficiency/README.md).
Read sanitized records first, then only necessary supporting evidence. Preserve up to three
proposals with target, evidence, tradeoff, validation method, and reviewed disposition.
Prepare proposed changes but do not apply them without approval. Trend reviews are requested
or approved-hook activities, not automatic weekly tasks or permanent learning.
Use only available evidence: session transcript, command/tool log, usage export, model name, elapsed time, tests, and task result. Ask for missing data only when necessary for a requested quantitative conclusion. Avoid ingesting secrets, credentials, or proprietary source contents unnecessarily.

## Procedure
1. Define the unit of comparison: completed task, session, or workflow. Separate tasks by difficulty and outcome.
2. Extract measurable fields when present: input/output tokens, premium requests, model, elapsed time, tool calls, repeated reads, retries, and validation outcome.
3. Label missing fields `not available`; distinguish exact metrics from estimates and proxies. Never convert tool-call counts into tokens or costs without a supported rate.
4. Flag likely waste: repeated unchanged file reads, oversized logs, unrelated searches, unnecessary full test runs, repeated failed approaches, or lengthy low-value output.
5. Check counterexamples: additional context, stronger models, or extra tests may be justified by correctness, security, and reduced rework.
6. Recommend up to three prioritized, concrete improvements, each with expected tradeoffs and a way to measure results.
7. When comparing before/after, use similar task types and report both efficiency and correctness; avoid causal claims from tiny samples.

## Test execution audit
Compare test selectors, outcomes, revisions or changed files, configuration, dependencies, and
environments before calling a run redundant. Distinguish duplicate successful runs from
justified retries, flaky-test investigation, required CI checks, different scopes, and reruns
after relevant changes. Report repeated failures separately with their evidence and root-cause
status; do not recommend suppressing failures or required validation. Review VS Code automatic
tasks, extension settings and watchers, and Actions triggers, classifiers and concurrency only
when their configuration or actual execution evidence is available. Attribute Actions minutes
and Copilot premium requests separately; neither measures the other.

## Report format
- **Evidence:** available data and coverage gaps
- **Baseline:** measured metrics, with units and source
- **Findings:** observations versus hypotheses clearly labeled
- **Recommendations:** action, tradeoff, validation metric
- **Next experiment:** one controlled comparison

## Cost safeguards
Premium requests and token counts are not interchangeable. Model-specific allowances and billing rules can change; use current account documentation or exports if exact cost is requested. Never claim direct access to GitHub billing or VS Code telemetry unless an actual tool provides it.
