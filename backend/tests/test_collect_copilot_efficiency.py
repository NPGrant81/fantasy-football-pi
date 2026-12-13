import json

import pytest

from scripts.collect_copilot_efficiency import collect_metrics, main, parse_timestamp


def test_collector_counts_events_without_exporting_contents():
    events = [
        {"type": "tool.execution_start", "data": {"arguments": "private"}},
        {"type": "tool.execution_complete", "data": {"success": False}},
        {
            "type": "session.usage_record",
            "data": {
                "usage": {"inputTokens": 12, "outputTokens": 3, "cost": 99},
            },
        },
    ]
    record = collect_metrics(map(json.dumps, events))
    assert record["metrics"]["tool_starts"] == 1
    assert record["metrics"]["tool_failures"] == 1
    assert record["metrics"]["input_tokens"] == 12
    assert record["metrics"]["output_tokens"] == 3
    assert record["metrics"]["duplicate_tests"] is None
    assert "private" not in json.dumps(record)
    assert "cost" not in record["metrics"]


def test_collector_reports_incomplete_usage_as_unknown():
    events = [
        {
            "type": "session.usage_record",
            "data": {
                "usage": {"inputTokens": 12, "outputTokens": 3},
            },
        },
        {
            "type": "session.usage_record",
            "data": {
                "usage": {"outputTokens": 0},
            },
        },
    ]
    metrics = collect_metrics(map(json.dumps, events))["metrics"]
    assert metrics["input_tokens"] is None
    assert metrics["output_tokens"] == 3
    assert collect_metrics([])["metrics"]["output_tokens"] is None


def test_collector_filters_timezone_aware_windows():
    events = [
        {"timestamp": timestamp, "type": "tool.execution_start"}
        for timestamp in ("2026-12-12T00:00:00Z", "2026-12-12T01:00:00Z")
    ]
    boundary = parse_timestamp("2026-12-11T17:00:00-08:00")
    record = collect_metrics(map(json.dumps, events), boundary, boundary)
    assert record["metrics"]["tool_starts"] == 1


@pytest.mark.parametrize("line", ["{", "[]", '{"data": null}'])
def test_collector_rejects_malformed_events_without_content(line):
    with pytest.raises(ValueError, match="Invalid event at line 1"):
        collect_metrics([line])


def test_cli_refuses_invalid_window_and_missing_input(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--events", str(tmp_path / "missing.jsonl")])
    assert exc.value.code == 1
    assert "Metrics collection failed" in capsys.readouterr().err
    with pytest.raises(SystemExit) as exc:
        main(
            [
                "--events",
                "unused",
                "--since",
                "2026-12-13T00:00:00Z",
                "--until",
                "2026-12-12T00:00:00Z",
            ]
        )
    assert exc.value.code == 2


def test_cli_prints_sanitized_record(tmp_path, capsys):
    events = tmp_path / "events.jsonl"
    events.write_text(
        json.dumps(
            {
                "type": "tool.execution_start",
                "data": {"arguments": "private"},
            }
        )
        + "\n",
        encoding="utf-8",
    )
    main(["--events", str(events)])
    output = capsys.readouterr().out
    assert json.loads(output)["metrics"]["tool_starts"] == 1
    assert "private" not in output
