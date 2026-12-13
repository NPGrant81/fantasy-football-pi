---
name: session-retrospective
description: 'Create concise, evidence-based session checkpoints and end-of-session retrospectives while managing context and durable memory. Use when: compressing a conversation, preparing a handoff, reviewing session progress, resuming after compaction, or assessing which lessons merit memory.'
argument-hint: 'Optional: checkpoint | retrospective | resume'
---

# Session Retrospective and Context Management

## Purpose and limits

Preserve the minimum information needed to continue work correctly without replaying the
conversation. A checkpoint is a handoff, not a full transcript or a substitute for source,
Git, test, or service state. A skill alone does not schedule itself, detect session termination,
compact a context window, reload itself, or guarantee that a host will expose a checkpoint to a
later conversation. Use only host-provided capabilities and report their actual availability.

## In-session checkpoint

Run when asked to compress, hand off, or review progress, or when the host signals that context
is being compacted. Do not interrupt an active user task solely to create routine notes.

1. Establish the current objective and any change of direction. Read existing checkpoints only
   as needed; inspect relevant current state when safe. Treat old summaries as leads, not proof.
2. Record a concise, sanitized handoff in the host's session artifact area when available. Do
   not put temporary handoffs in the repository or alter host-managed checkpoint files. If a
   session artifact area is unavailable, provide the handoff in the response instead.
3. Include, when applicable:
   - Objective and user decisions; current phase and next concrete action.
   - Repository, branch/worktree, changed files, commits and PR/issue references, and whether
     changes are uncommitted, pushed, merged or deployed.
   - Exact focused validation commands and outcomes; distinguish pass, fail, skipped, pending,
     interrupted and not run. Record relevant environmental blockers.
   - Open risks, unresolved feedback, dependencies, and work that must not be overwritten.
   - Any owned running process and required cleanup, if verified; do not infer process state.
4. Prefer pointers to specific files, tests, and durable artifacts over copied code or logs.
   Separate verified facts from assumptions and timestamp or recheck volatile state.
5. Tell the user where the handoff is saved and whether actual host compaction was available.
   Never claim to have compacted the conversation merely because a summary was written.

## End-of-session retrospective

When explicitly requested, or when the host provides an end-of-session hook, update the handoff
and briefly report completed work, remaining work, validation, blockers, and the next step.
Do not claim automatic end-of-session execution where no hook exists. If work is interrupted,
preserve it and state that validation and any pending operations need confirmation.

Evaluate potential durable memories separately from the handoff:

1. Keep only non-sensitive, durable, actionable preferences or verified conventions useful in
   future work. Do not save credentials, personal or sensitive data, transient status, speculative
   conclusions, or full conversation dumps.
2. Check existing memories for duplicates; upvote verified equivalents when supported. Select an
   available, correct scope and cite the user's exact preference or representative source evidence.
   If user versus repository scope is unclear, ask instead of guessing. If the correct scope or
   memory capability is unavailable, leave the fact in the handoff rather than mis-scoping it.
3. Store only eligible, nonduplicate facts through the host's memory interface. Report what was
   actually stored, upvoted, skipped, or unavailable; never describe a checkpoint as memory.
4. Recommend a specific process improvement only when supported by observed friction; do not
   silently alter project instructions, automation, or unrelated files.

## Resume and token discipline

Read the latest relevant handoff, then verify the branch, working tree, remote or issue status,
and running processes before acting on volatile claims. Follow links to source or test evidence
only when needed, and retain unresolved risks and user decisions in the active working context.
Keep summaries concise, use focused reads and bounded outputs, and avoid rereading unchanged
material. If the host supplies reliable usage or limits, use them; otherwise do not invent token
counts, thresholds, available headroom, or claims of an optimal operating range.
