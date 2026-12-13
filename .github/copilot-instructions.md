# Copilot Efficiency Orchestrator

Use the Coding Workflow Optimizer as coordinator and load only relevant phase skills.
Context Optimizer supplies scoped files/dependencies/tests; Coding Workflow Optimizer implements
and validates; Efficiency Auditor reviews evidence when requested or at a meaningful checkpoint.
Read `.github/copilot-efficiency/config.json` and its README for the shared record contract.
These are agent-interpreted conventions, not native configuration or automatic skill messaging.
Keep sanitized records in the host session artifact area; use the local metrics collector when
appropriate. Do not add an audit to every minor edit or invent missing measurements.
The auditor may prepare proposals, but policy, skill, model and automation changes require review
before application. Preserve approval/disposition and validation evidence for later comparisons.
Use requested weekly/monthly reviews or approved hooks; no automatic scheduling is implied.

## Test Execution Policy

- Start with the smallest tests that cover the change. Expand to related integration,
  security, regression, or end-to-end coverage when affected dependencies, risk, or
  an explicit requirement warrants it.
- Before running tests, identify the change and its dependencies, select validation,
  check whether existing results still apply, and assess whether broader tests are needed.
- Reuse a successful result only when the relevant code, tests, configuration, dependencies,
  environment, and test scope are unchanged and the result is available and trustworthy.
  Rerun when a failure, suspected flake, changed input, explicit request, or required gate
  warrants it. A narrower success does not replace a broader required check.
- Do not automatically run expensive suites on every save. Report executed tests and
  outcomes, and explain material skipped or unrun validation without presenting it as passed.
- Before merge or release, ensure applicable required CI checks pass on the relevant revision;
  high-risk changes may require broader validation. Do not bypass required gates to save time.
- For GitHub Actions, retain required check reporting. Use the existing change classifier
  and conditional jobs rather than adding workflow-level path filters to required workflows.
  Use concurrency and manual triggers only when safe for the event and workflow.

These instructions guide Copilot; they do not themselves disable editor extensions, watchers,
or CI jobs. Actions minutes and Copilot premium requests are separate cost categories.
