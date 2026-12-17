"""Read-only cross-year evidence collection for unresolved MFL player identities."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import html
import json
from pathlib import Path
import re
from typing import Any


REVIEW_FIELDS = {
    "season", "mfl_player_id", "player_name", "position", "nfl_team",
    "candidate_player_ids", "canonical_player_id", "decision", "approved",
}
PLAYER_FIELDS = {"season", "player_mfl_id", "player_name", "position", "nfl_team"}
EMPTY_EXPORT_FIELDS = [
    "season", "league_id", "source_system", "source_endpoint", "extracted_at_utc",
]


def _read_rows(
    path: Path, required: set[str], *, allow_empty_export: bool = False,
) -> list[tuple[int, int, dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        try:
            fieldnames = next(reader, None)
        except csv.Error as exc:
            raise ValueError(
                f"{path}:{reader.line_num}: malformed CSV header: {exc}"
            ) from exc
        if fieldnames is None:
            raise ValueError(f"{path}: missing CSV header")
        rows = []
        while True:
            line_start = reader.line_num + 1
            try:
                values = next(reader)
            except StopIteration:
                break
            except csv.Error as exc:
                raise ValueError(
                    f"{path}:{reader.line_num}: malformed CSV: {exc}"
                ) from exc
            line_end = reader.line_num
            if not values:
                continue
            if len(values) != len(fieldnames):
                raise ValueError(
                    f"{path}:{line_start}-{line_end}: malformed CSV row"
                )
            rows.append((line_start, line_end, dict(zip(fieldnames, values))))

        missing = required - set(fieldnames)
        if missing and not (
            allow_empty_export and not rows and fieldnames == EMPTY_EXPORT_FIELDS
        ):
            raise ValueError(f"{path}: missing columns {sorted(missing)}")
        return rows


def _id(value: str) -> str:
    if not re.fullmatch(r"[0-9]+", value.strip()):
        raise ValueError(f"Invalid numeric identifier: {value!r}")
    return str(int(value))


def _identity(name: str, position: str) -> tuple[str, str]:
    return " ".join(name.casefold().split()), position.strip().upper()


def analyze_history(
    *, review_path: Path, input_root: Path, start_year: int, end_year: int,
) -> dict[str, Any]:
    if start_year > end_year:
        raise ValueError("start_year must not exceed end_year")
    reviews = _read_rows(review_path, REVIEW_FIELDS)
    if not reviews:
        raise ValueError("Review contains no rows")
    observations: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_identity: dict[tuple[str, str], set[str]] = defaultdict(set)
    sources = []
    missing_years = []
    empty_years = []
    for year in range(start_year, end_year + 1):
        path = input_root / "players" / f"{year}.csv"
        if not path.exists():
            missing_years.append(year)
            continue
        player_rows = _read_rows(path, PLAYER_FIELDS, allow_empty_export=True)
        if not player_rows:
            empty_years.append(year)
        sources.append({
            "path": str(path.resolve()), "season": year, "rows": len(player_rows),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
        for line_start, line_end, row in player_rows:
            if row["season"].strip() != str(year):
                raise ValueError(
                    f"{path}:{line_start}-{line_end}: season does not match filename"
                )
            if not row["player_name"].strip() or not row["position"].strip():
                raise ValueError(
                    f"{path}:{line_start}-{line_end}: missing player name or position"
                )
            source_id = _id(row["player_mfl_id"])
            observation = {
                "season": year, "mfl_player_id": row["player_mfl_id"],
                "player_name": row["player_name"], "position": row["position"],
                "nfl_team": row["nfl_team"], "source_path": str(path.resolve()),
                "source_line": line_start, "source_line_end": line_end,
            }
            observations[source_id].append(observation)
            by_identity[_identity(row["player_name"], row["position"])].add(source_id)
    if not sources or all(source["rows"] == 0 for source in sources):
        raise ValueError("No nonempty player snapshots found in the requested range")

    results = []
    seen = set()
    for line_start, line_end, row in reviews:
        season = int(row["season"])
        source_id = _id(row["mfl_player_id"])
        key = (season, source_id)
        if key in seen:
            raise ValueError(
                f"{review_path}:{line_start}-{line_end}: duplicate season/MFL ID"
            )
        seen.add(key)
        if not row["player_name"].strip() or not row["position"].strip():
            raise ValueError(
                f"{review_path}:{line_start}-{line_end}: missing player name or position"
            )
        candidate_ids = row["candidate_player_ids"].split(";")
        for candidate in candidate_ids:
            _id(candidate)
        identity = _identity(row["player_name"], row["position"])
        history = observations.get(source_id, [])
        cross_year = [item for item in history if item["season"] != season]
        conflicting = [
            item for item in history
            if _identity(item["player_name"], item["position"]) != identity
        ]
        peers = [
            item
            for peer_id in sorted(by_identity.get(identity, set()) - {source_id})
            for item in observations[peer_id]
            if _identity(item["player_name"], item["position"]) == identity
        ]
        teams = sorted({
            item["nfl_team"].strip().upper() for item in cross_year
            if item["nfl_team"].strip().upper() not in {"", "FA", "UNK", "UNKNOWN"}
        })
        if conflicting:
            status = "source_identity_conflict"
        elif not cross_year:
            status = "no_cross_year_evidence"
        elif teams:
            status = "team_history_available"
        else:
            status = "only_fa_or_unknown_team_history"
        results.append({
            **row, "candidate_count": len(candidate_ids), "research_status": status,
            "cross_year_seasons": sorted({item["season"] for item in cross_year}),
            "cross_year_teams": teams, "same_id_history": history,
            "same_name_other_ids": peers, "conflicting_observations": conflicting,
            "review_source_line": line_start,
            "review_source_line_end": line_end,
            "suggested_canonical_player_id": "",
            "limitation": (
                "MFL history is source evidence, not a canonical database mapping; "
                "team changes and FA status do not prove or disprove identity."
            ),
        })
    return {
        "review_path": str(review_path.resolve()),
        "review_sha256": hashlib.sha256(review_path.read_bytes()).hexdigest(),
        "sources": sources, "missing_years": missing_years, "empty_years": empty_years,
        "rows": results, "row_count": len(results),
        "status_counts": dict(Counter(row["research_status"] for row in results)),
        "database_accessed": False, "decisions_changed": False,
    }


def write_reports(report: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=False)
    (output_dir / "evidence.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8",
    )
    fields = [
        "review_source_line", "review_source_line_end", "season", "mfl_player_id",
        "player_name", "position", "candidate_player_ids", "research_status",
        "cross_year_seasons", "cross_year_teams",
        "canonical_player_id", "decision", "approved",
    ]
    with (output_dir / "review.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in report["rows"]:
            writer.writerow({
                field: ";".join(map(str, row[field])) if isinstance(row[field], list)
                else row[field] for field in fields
            })
    sections = []
    for row in report["rows"]:
        title = html.escape(
            f'{row["mfl_player_id"]}: {row["player_name"]} ({row["position"]}) '
            f'— {row["research_status"]}'
        )
        evidence = html.escape(json.dumps({
            key: row[key] for key in (
                "review_source_line", "review_source_line_end",
                "candidate_player_ids", "same_id_history", "same_name_other_ids",
                "conflicting_observations",
            )
        }, indent=2))
        sections.append(f"<details><summary>{title}</summary><pre>{evidence}</pre></details>")
    summary = html.escape(json.dumps({
        key: report[key] for key in ("row_count", "status_counts", "missing_years", "empty_years")
    }, indent=2))
    (output_dir / "review.html").write_text(
        "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">"
        "<title>MFL identity research</title><h1>MFL cross-year identity evidence</h1>"
        "<p>Read-only research. No approvals or database changes. Expand a player "
        "to see source rows and provenance. Team history alone cannot select a "
        "canonical player; absence from these exports is not grounds for exclusion.</p>"
        f"<pre>{summary}</pre>" + "\n".join(sections) + "</html>\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--start-year", type=int, default=2002)
    parser.add_argument("--end-year", type=int, default=2011)
    parser.add_argument("--output-dir", type=Path, required=True, help="Must not already exist")
    args = parser.parse_args()
    report = analyze_history(
        review_path=args.review, input_root=args.input_root,
        start_year=args.start_year, end_year=args.end_year,
    )
    write_reports(report, args.output_dir)
    print(json.dumps({
        "row_count": report["row_count"], "status_counts": report["status_counts"],
        "missing_years": report["missing_years"], "empty_years": report["empty_years"],
        "output_dir": str(args.output_dir.resolve()),
        "database_accessed": False, "decisions_changed": False,
    }, indent=2))


if __name__ == "__main__":
    main()
