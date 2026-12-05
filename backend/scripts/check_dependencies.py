#!/usr/bin/env python3
"""Report outdated packages and known vulnerabilities in the current environment."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

ROOT = Path(__file__).parent.parent
LOCK = ROOT / "requirements-lock.txt"
REPORT_FILE = ROOT / "dependency-report.md"


def run_json(cmd, allowed_codes):
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"{' '.join(cmd)} timed out after 300 seconds") from exc
    if result.returncode not in allowed_codes:
        detail = result.stderr.strip() or result.stdout.strip() or "no error output"
        raise RuntimeError(f"{' '.join(cmd)} failed ({result.returncode}): {detail}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{' '.join(cmd)} returned invalid JSON") from exc


def list_outdated():
    data = run_json([sys.executable, "-m", "pip", "list", "--outdated", "--format=json"], {0})
    if not isinstance(data, list):
        raise RuntimeError("pip list returned an unexpected JSON structure")
    if any(
        not isinstance(package, dict)
        or any(not isinstance(package.get(key), str) or not package[key] for key in (
            "name", "version", "latest_version"
        ))
        for package in data
    ):
        raise RuntimeError("pip list returned malformed package entries")
    return data


def run_audit(lock_file=None):
    cmd = [sys.executable, "-m", "pip_audit", "--format=json", "--progress-spinner=off"]
    expected = None
    if lock_file is not None:
        expected = {}
        inventory = []
        for number, raw in enumerate(Path(lock_file).read_text(encoding="utf-8").splitlines(), 1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            try:
                requirement = Requirement(line)
                pins = list(requirement.specifier)
                if requirement.url or requirement.extras or len(pins) != 1 or pins[0].operator != "==":
                    raise RuntimeError(f"{lock_file}:{number} must contain one exact package pin")
                version = Version(pins[0].version)
            except (InvalidRequirement, InvalidVersion) as exc:
                raise RuntimeError(f"{lock_file}:{number} contains an invalid package pin") from exc
            name = canonicalize_name(requirement.name)
            if name in expected:
                raise RuntimeError(f"{lock_file}:{number} contains duplicate pin {name}")
            expected[name] = version
            inventory.append(f"{requirement.name}=={pins[0].version}")
        if not expected:
            raise RuntimeError(f"{lock_file} contains no package pins to audit")
        with TemporaryDirectory(prefix="ffpi-lock-audit-") as directory:
            audit_file = Path(directory) / "requirements.txt"
            audit_file.write_text("\n".join(inventory) + "\n", encoding="utf-8")
            cmd.extend(["--requirement", str(audit_file), "--no-deps", "--disable-pip"])
            data = run_json(cmd, {0, 1})
    else:
        data = run_json(cmd, {0, 1})
    if not isinstance(data, dict) or not isinstance(data.get("dependencies"), list):
        raise RuntimeError("pip-audit returned an unexpected JSON structure")
    for package in data["dependencies"]:
        if not isinstance(package, dict) or not isinstance(package.get("name"), str) or not package["name"]:
            raise RuntimeError("pip-audit returned a malformed package entry")
        if package.get("skip_reason"):
            raise RuntimeError(f"pip-audit skipped package {package['name']}: {package['skip_reason']}")
        if not isinstance(package.get("version"), str) or not isinstance(package.get("vulns"), list):
            raise RuntimeError(f"pip-audit returned malformed data for {package['name']}")
        for vulnerability in package["vulns"]:
            if (
                not isinstance(vulnerability, dict)
                or not isinstance(vulnerability.get("id"), str)
                or not vulnerability["id"]
                or not isinstance(vulnerability.get("fix_versions"), list)
                or any(not isinstance(version, str) for version in vulnerability["fix_versions"])
            ):
                raise RuntimeError(f"pip-audit returned a malformed advisory for {package['name']}")
    if expected is not None:
        reported = {}
        for package in data["dependencies"]:
            name = canonicalize_name(package["name"])
            if name in reported:
                raise RuntimeError(f"pip-audit returned duplicate package {name}")
            try:
                reported[name] = Version(package["version"])
            except InvalidVersion as exc:
                raise RuntimeError(f"pip-audit returned an invalid version for {name}") from exc
        missing = sorted(expected.keys() - reported.keys())
        unexpected = sorted(reported.keys() - expected.keys())
        mismatched = sorted(name for name in expected.keys() & reported.keys() if expected[name] != reported[name])
        if missing or unexpected or mismatched:
            raise RuntimeError(
                f"pip-audit lock inventory mismatch: missing={missing}, unexpected={unexpected}, "
                f"wrong_version={mismatched}"
            )
    return [package for package in data["dependencies"] if package.get("vulns")]


def main():
    parser = argparse.ArgumentParser(description="Dependency maintenance helper")
    parser.add_argument("--lock-file", action="store_true", help="also audit requirements-lock.txt")
    parser.add_argument("--fail-on-outdated", action="store_true", help="fail if packages are outdated")
    parser.add_argument("--fail-on-audit", action="store_true", help="fail if vulnerabilities are detected")
    parser.add_argument("files", nargs="*", help=argparse.SUPPRESS)
    args = parser.parse_args()

    try:
        outdated = list_outdated()
        audits = [("Installed environment", run_audit())]
        if args.lock_file:
            audits.append(("Backend lockfile", run_audit(LOCK)))
    except (RuntimeError, OSError) as exc:
        try:
            REPORT_FILE.write_text(f"# Dependency Report\n\nCheck failed: {exc}\n", encoding="utf-8")
        except OSError as report_error:
            parser.exit(2, f"Dependency check failed: {exc}; report could not be written: {report_error}\n")
        parser.exit(2, f"Dependency check failed: {exc}\n")

    lines = ["# Dependency Report", "", "## Outdated packages"]
    if outdated:
        for package in outdated:
            lines.append(f"- {package['name']}: {package['version']} -> {package['latest_version']}")
    else:
        lines.append("All installed packages are up to date.")

    lines.extend(["", "## Security audit"])
    for label, packages in audits:
        lines.extend(["", f"### {label}"])
        if not packages:
            lines.append("No advisories found.")
        for package in packages:
            for vulnerability in package["vulns"]:
                fixes = ", ".join(vulnerability.get("fix_versions", [])) or "no fix available"
                lines.append(f"- {package['name']} {package['version']}: {vulnerability['id']} (fix: {fixes})")

    report = "\n".join(lines) + "\n"
    try:
        REPORT_FILE.write_text(report, encoding="utf-8")
    except OSError as exc:
        parser.exit(2, f"Dependency report could not be written: {exc}\n")
    print(report)
    print(f"Report written to {REPORT_FILE}")

    if (args.fail_on_outdated and outdated) or (args.fail_on_audit and any(packages for _, packages in audits)):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
