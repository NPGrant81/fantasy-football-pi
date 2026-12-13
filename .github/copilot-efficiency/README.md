# Copilot Efficiency Toolkit 2.0

This is an instruction-based coordination contract, not native Copilot configuration.
The coding workflow skill coordinates relevant phases; skills do not communicate, schedule
themselves, or learn permanently. Read [config.json](config.json) once per applicable task.
Higher-priority instructions and required project checks take precedence.

## Shared record and workflow

Use [session-record.schema.json](session-record.schema.json) for a small shared JSON record
in the host session artifact area, not tracked session logs in the repository. If that area
is unavailable, provide a concise handoff instead. Omitted fields or `null` mean unavailable,
not zero or success. Keep task descriptions, selectors, and evidence sanitized.

1. Context Optimizer supplies files, dependency impact, test candidates, and unknowns.
2. Coding Workflow Optimizer records meaningful changes, test outcomes, reuse/skip reasons,
   revision/environment, and a checkpoint. It may use the local collector below.
3. Efficiency Auditor reads the record and only necessary supporting evidence. Propose up to
   three changes with evidence, tradeoffs and a validation method; never infer duplicates from
   counts alone. Record proposals and their disposition for future comparison.
4. On user approval, make a focused Git diff, validate changed instructions and relevant
   behavior, then record the outcome. Do not auto-edit skills, policies, model rules, or CI.

Apply lightweight coordination per task, checkpoint at meaningful/session-end boundaries,
review aggregates weekly and instructions monthly **when requested or through an explicitly
approved hook**. No background hook or scheduler is installed. Existing skills' test policy
remains authoritative; configuration is read by the agent, not enforced by an extension.

## Local metrics collection

From the repository root, run:

```powershell
python scripts\collect_copilot_efficiency.py --events "<host session folder>\events.jsonl"
```

Optional `--since` and `--until` accept timezone-aware ISO timestamps, inclusively.
The command reads locally, prints schema-compatible JSON, and never sends telemetry or
copies prompts, code, tool arguments/results, credentials, or event contents into its output.
Save the result only in the host artifact area if desired. Errors fail explicitly.

Counts describe observed events, not test cases, completed tasks, or unnecessary operations.
Missing/incomplete token fields produce `null`; duplicate reads/tests and premium requests
remain unknown. Model, time, cache and cost accounting are not inferred. Record relevant
model/environment and task completion evidence separately when available.

Compare matched tasks using the same model, environment, scope and acceptance criteria, ideally
fresh sessions. Include correctness and coverage alongside efficiency; small samples and reused
knowledge do not establish causation. Actions minutes and Copilot charges are separate.
