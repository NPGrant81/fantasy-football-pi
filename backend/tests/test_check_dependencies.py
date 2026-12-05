import json
from types import SimpleNamespace

import pytest

from backend.scripts import check_dependencies


def test_audit_reports_vulnerable_packages_and_uses_pip_audit(monkeypatch):
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(
            returncode=1,
            stdout=json.dumps(
                {"dependencies": [
                    {"name": "safe", "version": "1", "vulns": []},
                    {"name": "risky", "version": "2", "vulns": [{"id": "TEST-1", "fix_versions": ["3"]}]},
                ]}
            ),
            stderr="Found vulnerability",
        )

    monkeypatch.setattr(check_dependencies.subprocess, "run", run)
    result = check_dependencies.run_audit(check_dependencies.LOCK)
    assert [package["name"] for package in result] == ["risky"]
    assert calls[0][1:3] == ["-m", "pip_audit"]
    assert "--no-deps" in calls[0]
    assert str(check_dependencies.LOCK) in calls[0]


@pytest.mark.parametrize(
    "returncode,stdout",
    [(2, ""), (0, "not json"), (0, '{"dependencies": null}')],
)
def test_audit_fails_explicitly_when_unavailable_or_invalid(monkeypatch, returncode, stdout):
    monkeypatch.setattr(
        check_dependencies.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=returncode, stdout=stdout, stderr="audit error"),
    )
    with pytest.raises(RuntimeError):
        check_dependencies.run_audit()


def test_audit_fails_explicitly_when_a_package_was_skipped(monkeypatch):
    output = {"dependencies": [{"name": "local-package", "skip_reason": "not on PyPI"}]}
    monkeypatch.setattr(
        check_dependencies.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=json.dumps(output), stderr=""),
    )
    with pytest.raises(RuntimeError, match="local-package"):
        check_dependencies.run_audit()


def test_main_fails_on_findings_and_writes_report(monkeypatch, tmp_path):
    monkeypatch.setattr(check_dependencies, "list_outdated", lambda: [])
    monkeypatch.setattr(
        check_dependencies,
        "run_audit",
        lambda *args: [{"name": "risky", "version": "2", "vulns": [{"id": "TEST-1", "fix_versions": []}]}],
    )
    monkeypatch.setattr(check_dependencies, "REPORT_FILE", tmp_path / "report.md")
    monkeypatch.setattr("sys.argv", ["check_dependencies.py", "--fail-on-audit"])
    assert check_dependencies.main() == 1
    assert "risky 2: TEST-1 (fix: no fix available)" in check_dependencies.REPORT_FILE.read_text(encoding="utf-8")


def test_main_does_not_report_success_when_audit_fails(monkeypatch, tmp_path, capsys):
    def fail_audit():
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(check_dependencies, "list_outdated", lambda: [])
    monkeypatch.setattr(check_dependencies, "run_audit", fail_audit)
    monkeypatch.setattr(check_dependencies, "REPORT_FILE", tmp_path / "report.md")
    monkeypatch.setattr("sys.argv", ["check_dependencies.py", "--fail-on-audit"])
    with pytest.raises(SystemExit) as exc:
        check_dependencies.main()
    assert exc.value.code == 2
    assert "audit unavailable" in capsys.readouterr().err
    report = check_dependencies.REPORT_FILE.read_text(encoding="utf-8")
    assert "Check failed: audit unavailable" in report
    assert "No advisories found" not in report


@pytest.mark.parametrize("package", [
    None,
    {"name": "bad", "version": "1"},
    {"name": "bad", "version": "1", "vulns": [None]},
    {"name": "bad", "version": "1", "vulns": [{"id": "TEST", "fix_versions": "2"}]},
])
def test_audit_rejects_malformed_entries_instead_of_reporting_success(monkeypatch, package):
    monkeypatch.setattr(
        check_dependencies.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stdout=json.dumps({"dependencies": [package]}), stderr=""
        ),
    )
    with pytest.raises(RuntimeError, match="malformed"):
        check_dependencies.run_audit()


def test_timeout_is_an_explicit_error_and_replaces_stale_success_report(monkeypatch, tmp_path):
    def timeout(command, **kwargs):
        raise check_dependencies.subprocess.TimeoutExpired(command, kwargs["timeout"])

    report = tmp_path / "report.md"
    report.write_text("No advisories found.", encoding="utf-8")
    monkeypatch.setattr(check_dependencies, "REPORT_FILE", report)
    monkeypatch.setattr(check_dependencies.subprocess, "run", timeout)
    monkeypatch.setattr("sys.argv", ["check_dependencies.py", "--fail-on-audit"])
    with pytest.raises(SystemExit) as exc:
        check_dependencies.main()
    assert exc.value.code == 2
    assert "timed out" in report.read_text(encoding="utf-8")
    assert "No advisories found" not in report.read_text(encoding="utf-8")
