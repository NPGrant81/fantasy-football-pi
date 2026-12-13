"""Collect sanitized counters from a local Copilot session event stream."""

import argparse
import json
from datetime import datetime
from pathlib import Path


def parse_timestamp(value):
    timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("Timestamp must include a timezone")
    return timestamp


def collect_metrics(lines, since=None, until=None):
    metrics = {
        "source": "local session events",
        "tool_starts": 0,
        "tool_completions": 0,
        "tool_failures": 0,
        "usage_records": 0,
        "input_tokens": None,
        "output_tokens": None,
        "duplicate_reads": None,
        "duplicate_tests": None,
        "premium_requests": None,
    }
    totals = {"input_tokens": 0, "output_tokens": 0}
    complete = dict.fromkeys(totals, True)
    for number, line in enumerate(lines, 1):
        try:
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError("Event must be an object")
            if since is not None or until is not None:
                timestamp = parse_timestamp(event["timestamp"])
                if since is not None and timestamp < since:
                    continue
                if until is not None and timestamp > until:
                    continue
            kind = event.get("type")
            data = event.get("data", {})
            if not isinstance(data, dict):
                raise ValueError("Event data must be an object")
            if kind == "tool.execution_start":
                metrics["tool_starts"] += 1
            elif kind == "tool.execution_complete":
                metrics["tool_completions"] += 1
                if data.get("success") is False:
                    metrics["tool_failures"] += 1
            elif kind == "session.usage_record":
                metrics["usage_records"] += 1
                usage = data.get("usage", {})
                if not isinstance(usage, dict):
                    raise ValueError("Usage must be an object")
                for field, key in (
                    ("input_tokens", "inputTokens"),
                    ("output_tokens", "outputTokens"),
                ):
                    value = usage.get(key)
                    if type(value) is int and value >= 0:
                        totals[field] += value
                    else:
                        complete[field] = False
        except (ValueError, TypeError, KeyError) as exc:
            raise ValueError(f"Invalid event at line {number}") from exc
    for field in totals:
        if metrics["usage_records"] and complete[field]:
            metrics[field] = totals[field]
    return {"schema_version": "2.0", "metrics": metrics}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--since", type=parse_timestamp)
    parser.add_argument("--until", type=parse_timestamp)
    args = parser.parse_args(argv)
    if args.since and args.until and args.since > args.until:
        parser.error("--since must not be later than --until")
    try:
        with args.events.open(encoding="utf-8") as stream:
            record = collect_metrics(stream, args.since, args.until)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(1, f"Metrics collection failed: {type(exc).__name__}\n")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
