import csv

import pytest

from backend.scripts.analyze_mfl_identity_history import analyze_history, write_reports


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _review(tmp_path):
    path = tmp_path / "review.csv"
    _write(path, [{
        "season": "2004", "mfl_player_id": "0012", "player_name": "Lewis, Jermaine",
        "position": "WR", "nfl_team": "FA", "candidate_player_ids": "101;102",
        "canonical_player_id": "", "decision": "", "approved": "no",
    }])
    return path


def _player(season, source_id="12", name="Lewis, Jermaine", team="FA"):
    return {
        "season": str(season), "player_mfl_id": source_id, "player_name": name,
        "position": "WR", "nfl_team": team,
    }


def test_collects_cross_year_history_without_selecting_or_approving_mapping(tmp_path):
    review = _review(tmp_path)
    original = review.read_bytes()
    _write(tmp_path / "players" / "2003.csv", [
        _player(2003, team="JAC"), _player(2003, source_id="99", team="DET"),
    ])
    _write(tmp_path / "players" / "2004.csv", [_player(2004)])
    _write(tmp_path / "players" / "2005.csv", [_player(2005, team="HOU")])
    report = analyze_history(
        review_path=review, input_root=tmp_path, start_year=2003, end_year=2005,
    )
    row = report["rows"][0]
    assert row["research_status"] == "team_history_available"
    assert row["cross_year_seasons"] == [2003, 2005]
    assert row["cross_year_teams"] == ["HOU", "JAC"]
    assert [item["mfl_player_id"] for item in row["same_name_other_ids"]] == ["99"]
    assert row["suggested_canonical_player_id"] == row["decision"] == ""
    assert row["approved"] == "no"
    assert row["same_id_history"][0]["source_line"] == 2
    assert row["same_id_history"][0]["source_line_end"] == 2
    assert row["review_source_line"] == 2
    assert row["review_source_line_end"] == 2
    assert report["sources"][0]["sha256"]
    write_reports(report, tmp_path / "output")
    assert review.read_bytes() == original
    assert (tmp_path / "output" / "evidence.json").exists()
    with pytest.raises(FileExistsError):
        write_reports(report, tmp_path / "output")


def test_accepts_metadata_only_empty_snapshot_when_other_year_has_data(tmp_path):
    review = _review(tmp_path)
    empty_snapshot = tmp_path / "players" / "2003.csv"
    empty_snapshot.parent.mkdir(parents=True, exist_ok=True)
    empty_snapshot.write_text(
        "season,league_id,source_system,source_endpoint,extracted_at_utc\n",
        encoding="utf-8",
    )
    _write(tmp_path / "players" / "2004.csv", [_player(2004)])

    report = analyze_history(
        review_path=review, input_root=tmp_path, start_year=2003, end_year=2004,
    )

    assert report["empty_years"] == [2003]
    assert report["sources"][0]["rows"] == 0
    assert report["rows"][0]["research_status"] == "no_cross_year_evidence"


def test_reports_physical_line_spans_for_blank_lines_and_multiline_csv(tmp_path):
    review = _review(tmp_path)
    review_text = review.read_text(encoding="utf-8")
    review_text = review_text.replace("Lewis, Jermaine", "Lewis,\nJermaine")
    review.write_text(review_text.replace("\n", "\n\n", 1), encoding="utf-8")
    player = _player(2003, name="Lewis,\nJermaine", team="JAC")
    _write(tmp_path / "players" / "2003.csv", [player])
    source = tmp_path / "players" / "2003.csv"
    source_text = source.read_text(encoding="utf-8")
    source.write_text(source_text.replace("\n", "\n\n", 1), encoding="utf-8")

    report = analyze_history(
        review_path=review, input_root=tmp_path, start_year=2003, end_year=2003,
    )
    row = report["rows"][0]

    assert row["review_source_line"] == 3
    assert row["review_source_line_end"] == 4
    assert row["same_id_history"][0]["source_line"] == 3
    assert row["same_id_history"][0]["source_line_end"] == 4
    assert row["research_status"] == "team_history_available"
    output = tmp_path / "output"
    write_reports(report, output)
    with (output / "review.csv").open(encoding="utf-8", newline="") as handle:
        exported_row = next(csv.DictReader(handle))
    assert exported_row["review_source_line"] == "3"
    assert exported_row["review_source_line_end"] == "4"


def test_flags_same_id_conflicts_and_escapes_html(tmp_path):
    review = _review(tmp_path)
    _write(tmp_path / "players" / "2003.csv", [
        _player(2003, name="<script>alert(1)</script>", team="DET"),
    ])
    report = analyze_history(
        review_path=review, input_root=tmp_path, start_year=2003, end_year=2005,
    )
    assert report["rows"][0]["research_status"] == "source_identity_conflict"
    assert len(report["rows"][0]["conflicting_observations"]) == 1
    assert report["missing_years"] == [2004, 2005]
    write_reports(report, tmp_path / "output")
    rendered = (tmp_path / "output" / "review.html").read_text(encoding="utf-8")
    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered


@pytest.mark.parametrize("same_season_only", [False, True])
def test_reports_fa_only_or_no_cross_year_evidence(tmp_path, same_season_only):
    review = _review(tmp_path)
    year = 2004 if same_season_only else 2003
    _write(tmp_path / "players" / f"{year}.csv", [_player(year)])
    report = analyze_history(
        review_path=review, input_root=tmp_path, start_year=2003, end_year=2005,
    )
    expected = "no_cross_year_evidence" if same_season_only else "only_fa_or_unknown_team_history"
    assert report["rows"][0]["research_status"] == expected
    assert report["rows"][0]["cross_year_teams"] == []


def test_rejects_mismatched_seasons_and_malformed_sources(tmp_path):
    review = _review(tmp_path)
    source = tmp_path / "players" / "2003.csv"
    _write(source, [_player(2005)])
    with pytest.raises(ValueError, match="season does not match filename"):
        analyze_history(
            review_path=review, input_root=tmp_path, start_year=2003, end_year=2005,
        )
    source.write_text("season,player_mfl_id\n2003,12\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing columns"):
        analyze_history(
            review_path=review, input_root=tmp_path, start_year=2003, end_year=2005,
        )


def test_rejects_metadata_only_header_when_snapshot_has_rows(tmp_path):
    review = _review(tmp_path)
    snapshot = tmp_path / "players" / "2003.csv"
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    snapshot.write_text(
        "season,league_id,source_system,source_endpoint,extracted_at_utc\n"
        "2003,1,mfl,players,2026-10-07T00:00:00Z\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="missing columns"):
        analyze_history(
            review_path=review, input_root=tmp_path, start_year=2003, end_year=2003,
        )


def test_rejects_malformed_quoted_source_row(tmp_path):
    review = _review(tmp_path)
    snapshot = tmp_path / "players" / "2003.csv"
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    snapshot.write_text(
        "season,player_mfl_id,player_name,position,nfl_team\n"
        '2003,12,"Lewis, Jermaine"junk,WR,JAC\n',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match=r"2003\.csv:2: malformed CSV"):
        analyze_history(
            review_path=review, input_root=tmp_path, start_year=2003, end_year=2003,
        )
