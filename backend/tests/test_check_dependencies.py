import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.scripts import check_dependencies


def test_audit_reports_vulnerable_packages_and_uses_all_platform_inventory(monkeypatch, tmp_path):
    calls = []
    contents = []
    lock = tmp_path / "lock.txt"
    original = 'safe==1; sys_platform == "win32"\nrisky==2; sys_platform == "linux"\n'
    lock.write_text(original, encoding="utf-8")

    def run(command, **kwargs):
        calls.append(command)
        contents.append(Path(command[command.index("--requirement") + 1]).read_text(encoding="utf-8"))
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
    result = check_dependencies.run_audit(lock)
    assert [package["name"] for package in result] == ["risky"]
    assert calls[0][1:3] == ["-m", "pip_audit"]
    assert "--no-deps" in calls[0]
    assert "--disable-pip" in calls[0]
    assert contents == ["safe==1\nrisky==2\n"]
    assert lock.read_text(encoding="utf-8") == original
    assert not Path(calls[0][calls[0].index("--requirement") + 1]).exists()


@pytest.mark.parametrize("packages,issue", [
    ([{"name": "safe", "version": "1", "vulns": []}], "missing"),
    ([
        {"name": "safe", "version": "1", "vulns": []},
        {"name": "pywin32", "version": "999", "vulns": []},
    ], "wrong_version"),
    ([
        {"name": "safe", "version": "1", "vulns": []},
        {"name": "pywin32", "version": "311", "vulns": []},
        {"name": "safe", "version": "1", "vulns": []},
    ], "duplicate"),
])
def test_lock_audit_rejects_omitted_platform_pins_wrong_versions_and_duplicates(
    monkeypatch, tmp_path, packages, issue
):
    lock = tmp_path / "lock.txt"
    lock.write_text('safe==1\npywin32==311; sys_platform == "win32"\n', encoding="utf-8")
    monkeypatch.setattr(
        check_dependencies, "run_json", lambda *args: {"dependencies": packages},
    )
    with pytest.raises(RuntimeError, match=issue):
        check_dependencies.run_audit(lock)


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
