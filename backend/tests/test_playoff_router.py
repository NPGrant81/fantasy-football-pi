from datetime import datetime, timezone
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
# TestClient fixture comes from backend/conftest.py, no need to import it here
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).parent.parent))

import models
from backend.database import get_db
from backend.main import app, CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from backend.core.security import ACCESS_TOKEN_COOKIE_NAME, create_access_token, get_current_user

CURRENT_SEASON = datetime.now(timezone.utc).year


@pytest.fixture
def api_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    models.Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    try:
        yield db, TestingSessionLocal
    finally:
        db.close()


@pytest.fixture(autouse=True)
def override_db(api_db):
    db, _ = api_db
    def override_get_db():
        try:
            yield db
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        is_commissioner=True, league_id=1
    )
    yield
    app.dependency_overrides.clear()


def make_league_with_users(db, num_users=4):
    league = models.League(name='L1')
    db.add(league)
    db.commit()
    db.refresh(league)
    users = []
    for i in range(num_users):
        u = models.User(username=f'user{i}', email=None, hashed_password='h', league_id=league.id)
        db.add(u)
        users.append(u)
    db.commit()
    return league, users


def _add_completed_matchup(db, *, league_id, season, week, home_team_id, away_team_id, home_score, away_score):
    db.add(
        models.Matchup(
            league_id=league_id,
            season=season,
            week=week,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            home_score=home_score,
            away_score=away_score,
            is_completed=True,
            is_playoff=False,
        )
    )


def test_default_settings_and_update(client, api_db):
    db, _ = api_db
    league, _ = make_league_with_users(db)

    # GET default
    res = client.get(f'/playoffs/settings?league_id={league.id}')
    assert res.status_code == 200
    data = res.json()
    assert data['playoff_qualifiers'] == 6

    # PATCH qualifiers to 8
    patch = {'playoff_qualifiers': 8}
    res2 = client.patch(f'/playoffs/settings?league_id={league.id}', json=patch)
    assert res2.status_code == 200
    assert res2.json()['playoff_qualifiers'] == 8


def test_update_settings_rejects_invalid_payload(client, api_db):
    db, _ = api_db
    league, _ = make_league_with_users(db)

    invalid_patch = {
        'playoff_qualifiers': 7,
        'playoff_tiebreakers': ['wins', 'wins', 'coin_flip'],
    }
    res = client.patch(f'/playoffs/settings?league_id={league.id}', json=invalid_patch)
    assert res.status_code == 400


def test_generate_and_retrieve_bracket(client, api_db):
    db, _ = api_db
    league, users = make_league_with_users(db, num_users=6)

    # generate bracket for the current season
    payload = {'league_id': league.id, 'season': CURRENT_SEASON}
    res = client.post('/playoffs/generate', json=payload)
    assert res.status_code == 200
    assert res.json()['status'] == 'ok'

    # retrieve bracket
    res2 = client.get(f'/playoffs/bracket?league_id={league.id}&season={CURRENT_SEASON}')
    assert res2.status_code == 200
    bracket = res2.json()
    assert 'championship' in bracket
    # number of matches should equal qualifiers/2 rounded up (top seeds byes included)
    assert len(bracket['championship']) > 0
    # ensure at least one match has match_id
    assert isinstance(bracket['championship'][0]['match_id'], str)

    # override first match authoritatively
    first_id = bracket['championship'][0]['match_id']
    # suppose team_1_id is present
    team1 = bracket['championship'][0].get('team_1_id')
    res_override = client.put(f'/playoffs/match/{first_id}/override?league_id={league.id}&season={CURRENT_SEASON}',
                              json={'winner_team_id': team1})
    assert res_override.status_code == 200
    assert res_override.json()['status'] == 'overridden'

    # reseed round 2 based on these results
    res_reseed = client.post('/playoffs/reseed', json={'league_id': league.id, 'season': CURRENT_SEASON})
    assert res_reseed.status_code == 200
    assert res_reseed.json()['status'] == 'reseeded'

    # snapshot the bracket
    res_snap = client.post('/playoffs/snapshot', json={'league_id': league.id, 'season': CURRENT_SEASON})
    assert res_snap.status_code == 200
    snapbody = res_snap.json()
    assert snapbody['status'] == 'snapped'
    assert isinstance(snapbody['id'], int)


def test_generate_bracket_does_not_replace_existing_progression(client, api_db):
    db, _ = api_db
    league, users = make_league_with_users(db, num_users=4)
    existing_match = models.PlayoffMatch(
        league_id=league.id,
        season=CURRENT_SEASON,
        match_id="r1_m1",
        round=1,
        team_1_id=users[0].id,
        team_2_id=users[1].id,
        team_1_score=125.5,
        team_2_score=108.0,
    )
    db.add(existing_match)
    db.commit()

    response = client.post(
        "/playoffs/generate",
        json={"league_id": league.id, "season": existing_match.season},
    )

    assert response.status_code == 409
    db.refresh(existing_match)
    assert existing_match.team_1_id == users[0].id
    assert existing_match.team_2_id == users[1].id
    assert existing_match.team_1_score == 125.5
    assert existing_match.team_2_score == 108.0


@pytest.mark.parametrize(
    "is_commissioner,user_league_id",
    [(False, 1), (True, 2)],
)
def test_generate_bracket_requires_commissioner_for_own_league(
    client, api_db, is_commissioner, user_league_id
):
    db, _ = api_db
    league, _ = make_league_with_users(db, num_users=4)
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        is_commissioner=is_commissioner, league_id=user_league_id
    )

    response = client.post(
        "/playoffs/generate",
        json={"league_id": league.id, "season": CURRENT_SEASON},
    )

    assert response.status_code == 403
    assert db.query(models.PlayoffMatch).count() == 0
    assert db.query(models.PlayoffSnapshot).count() == 0


def test_authenticated_commissioner_can_generate_bracket(client, api_db):
    db, _ = api_db
    league, users = make_league_with_users(db, num_users=4)
    users[0].is_commissioner = True
    db.commit()
    app.dependency_overrides.pop(get_current_user)
    token = create_access_token({"sub": users[0].username})

    response = client.post(
        "/playoffs/generate",
        cookies={ACCESS_TOKEN_COOKIE_NAME: token, CSRF_COOKIE_NAME: "test-csrf"},
        headers={CSRF_HEADER_NAME: "test-csrf"},
        json={"league_id": league.id, "season": CURRENT_SEASON},
    )

    assert response.status_code == 200
    assert db.query(models.PlayoffMatch).filter_by(league_id=league.id).count() > 0


def test_generate_bracket_rejects_historical_season_without_current_data(client, api_db):
    db, _ = api_db
    league, _ = make_league_with_users(db, num_users=4)
    historical_season = datetime.now(timezone.utc).year - 1

    response = client.post(
        "/playoffs/generate",
        json={"league_id": league.id, "season": historical_season},
    )

    assert response.status_code == 400
    assert (
        db.query(models.PlayoffMatch)
        .filter_by(league_id=league.id, season=historical_season)
        .count()
        == 0
    )
    assert (
        db.query(models.LeagueSettings)
        .filter_by(league_id=league.id)
        .count()
        == 0
    )


def test_generate_bracket_preserves_a_snapshot_without_match_rows(client, api_db):
    db, _ = api_db
    league, _ = make_league_with_users(db, num_users=4)
    snapshot = models.PlayoffSnapshot(
        league_id=league.id,
        season=CURRENT_SEASON,
        data={"championship": [{"match_id": "saved_final"}], "consolation": []},
    )
    db.add(snapshot)
    db.commit()

    response = client.post(
        "/playoffs/generate",
        json={"league_id": league.id, "season": CURRENT_SEASON},
    )

    assert response.status_code == 409
    db.refresh(snapshot)
    assert snapshot.data["championship"][0]["match_id"] == "saved_final"
    assert db.query(models.PlayoffMatch).filter_by(league_id=league.id).count() == 0


def test_empty_historical_bracket_does_not_return_current_matches(client, api_db):
    db, _ = api_db
    league, users = make_league_with_users(db, num_users=4)
    current_match = models.PlayoffMatch(
        league_id=league.id,
        season=CURRENT_SEASON,
        match_id="current_r1_m1",
        round=1,
        team_1_id=users[0].id,
        team_2_id=users[1].id,
    )
    db.add(current_match)
    db.commit()

    response = client.get(
        f"/playoffs/bracket?league_id={league.id}&season={CURRENT_SEASON - 1}"
    )

    assert response.status_code == 404
    assert (
        db.query(models.PlayoffMatch)
        .filter_by(league_id=league.id, season=CURRENT_SEASON)
        .one()
        .match_id
        == "current_r1_m1"
    )


def test_get_bracket_does_not_create_settings_or_change_matches(client, api_db):
    db, _ = api_db
    league, users = make_league_with_users(db, num_users=4)
    season = CURRENT_SEASON
    existing_match = models.PlayoffMatch(
        league_id=league.id,
        season=season,
        match_id="r1_m1",
        round=1,
        team_1_id=users[0].id,
        team_2_id=users[1].id,
        team_1_score=125.5,
        team_2_score=108.0,
    )
    db.add(existing_match)
    db.commit()
    existing_match_id = existing_match.id

    response = client.get(f"/playoffs/bracket?league_id={league.id}&season={season}")

    assert response.status_code == 200
    assert (
        db.query(models.LeagueSettings)
        .filter(models.LeagueSettings.league_id == league.id)
        .count()
        == 0
    )
    persisted_match = db.query(models.PlayoffMatch).filter_by(id=existing_match_id).one()
    assert persisted_match.team_1_id == users[0].id
    assert persisted_match.team_2_id == users[1].id
    assert persisted_match.team_1_score == 125.5
    assert persisted_match.team_2_score == 108.0


def test_historical_bracket_does_not_derive_missing_consolation_from_current_settings(
    client, api_db
):
    db, _ = api_db
    league, users = make_league_with_users(db, num_users=4)
    season = CURRENT_SEASON - 1
    db.add(
        models.LeagueSettings(
            league_id=league.id,
            playoff_qualifiers=2,
            playoff_consolation=True,
        )
    )
    existing_match = models.PlayoffMatch(
        league_id=league.id,
        season=season,
        match_id="hist_r1_m1",
        round=1,
        team_1_id=users[0].id,
        team_2_id=users[1].id,
    )
    db.add(existing_match)
    db.commit()

    response = client.get(f"/playoffs/bracket?league_id={league.id}&season={season}")

    assert response.status_code == 200
    body = response.json()
    assert body["championship"][0]["match_id"] == "hist_r1_m1"
    assert body["consolation"] == []
    assert body["seeding_policy"] is None
    assert body["meta"]["source"] == "matches_fallback"
    assert "current settings" not in " ".join(body["meta"]["warnings"]).lower()


def test_seasons_endpoint_returns_sorted_list(client, api_db):
    db, _ = api_db
    league, users = make_league_with_users(db, num_users=6)
    # create matches for two seasons
    db.add(models.PlayoffMatch(league_id=league.id, season=2024, match_id='a', round=1))
    db.add(models.PlayoffMatch(league_id=league.id, season=2025, match_id='b', round=1))
    db.commit()

    res = client.get(f'/playoffs/seasons?league_id={league.id}')
    assert res.status_code == 200
    data = res.json()
    assert data == [2025, 2024]

    # also verify it returns empty when no matches exist for a new league
    newleague = models.League(name='empty')
    db.add(newleague)
    db.commit()
    res2 = client.get(f'/playoffs/seasons?league_id={newleague.id}')
    assert res2.status_code == 200
    assert res2.json() == []


def test_generate_bracket_uses_dynamic_4_team_structure(client, api_db):
    db, _ = api_db
    league, _ = make_league_with_users(db, num_users=8)

    patch_res = client.patch(
        f'/playoffs/settings?league_id={league.id}',
        json={'playoff_qualifiers': 4, 'playoff_consolation': True},
    )
    assert patch_res.status_code == 200

    generate_res = client.post('/playoffs/generate', json={'league_id': league.id, 'season': CURRENT_SEASON})
    assert generate_res.status_code == 200

    bracket_res = client.get(f'/playoffs/bracket?league_id={league.id}&season={CURRENT_SEASON}')
    assert bracket_res.status_code == 200
    body = bracket_res.json()

    championship = body['championship']
    assert len(championship) == 2
    assert all(not m.get('is_bye') for m in championship)
    assert body['seeding_policy']['playoff_qualifiers'] == 4


def test_generate_bracket_uses_dynamic_6_team_structure_with_byes(client, api_db):
    db, _ = api_db
    league, _ = make_league_with_users(db, num_users=8)

    patch_res = client.patch(
        f'/playoffs/settings?league_id={league.id}',
        json={'playoff_qualifiers': 6, 'playoff_consolation': True},
    )
    assert patch_res.status_code == 200

    generate_res = client.post('/playoffs/generate', json={'league_id': league.id, 'season': CURRENT_SEASON})
    assert generate_res.status_code == 200

    bracket_res = client.get(f'/playoffs/bracket?league_id={league.id}&season={CURRENT_SEASON}')
    assert bracket_res.status_code == 200
    body = bracket_res.json()

    championship = body['championship']
    assert len(championship) == 4
    assert len([m for m in championship if m.get('is_bye')]) == 2
    assert body['seeding_policy']['playoff_qualifiers'] == 6


def test_generate_bracket_respects_consolation_toggle(client, api_db):
    db, _ = api_db
    league, _ = make_league_with_users(db, num_users=10)

    patch_res = client.patch(
        f'/playoffs/settings?league_id={league.id}',
        json={'playoff_qualifiers': 6, 'playoff_consolation': False},
    )
    assert patch_res.status_code == 200

    generate_res = client.post('/playoffs/generate', json={'league_id': league.id, 'season': CURRENT_SEASON})
    assert generate_res.status_code == 200

    bracket_res = client.get(f'/playoffs/bracket?league_id={league.id}&season={CURRENT_SEASON}')
    assert bracket_res.status_code == 200
    body = bracket_res.json()

    assert body['consolation'] == []
    assert body['seeding_policy']['playoff_consolation'] is False


def test_get_bracket_falls_back_to_historical_snapshot_when_matches_missing(client, api_db):
    db, _ = api_db
    league, _ = make_league_with_users(db, num_users=4)

    db.add(
        models.PlayoffSnapshot(
            league_id=league.id,
            season=2024,
            data={
                "championship": [
                    {
                        "match_id": "hist_r1_m1",
                        "round": 1,
                        "is_bye": False,
                        "team_1_id": None,
                        "team_2_id": None,
                        "winner_to": None,
                    }
                ],
                "consolation": [],
            },
        )
    )
    db.commit()

    res = client.get(f'/playoffs/bracket?league_id={league.id}&season=2024')

    assert res.status_code == 200
    body = res.json()
    assert body["championship"][0]["match_id"] == "hist_r1_m1"
    assert body["meta"]["source"] == "snapshot"
    assert body["meta"]["is_historical"] is True


def test_generate_bracket_promotes_division_winners_to_top_seeds(client, api_db):
    db, _ = api_db
    league, users = make_league_with_users(db, num_users=6)

    east = models.Division(league_id=league.id, season=CURRENT_SEASON, name="East", order_index=1)
    west = models.Division(league_id=league.id, season=CURRENT_SEASON, name="West", order_index=2)
    db.add_all([east, west])
    db.commit()
    db.refresh(east)
    db.refresh(west)

    users[0].division_id = east.id
    users[1].division_id = east.id
    users[2].division_id = east.id
    users[3].division_id = west.id
    users[4].division_id = west.id
    users[5].division_id = west.id

    league.settings = models.LeagueSettings(
        league_id=league.id,
        divisions_enabled=True,
        division_count=2,
        playoff_qualifiers=4,
        playoff_consolation=True,
    )
    db.add(league.settings)

    _add_completed_matchup(
        db,
        league_id=league.id,
        season=CURRENT_SEASON,
        week=1,
        home_team_id=users[0].id,
        away_team_id=users[1].id,
        home_score=100,
        away_score=80,
    )
    _add_completed_matchup(
        db,
        league_id=league.id,
        season=CURRENT_SEASON,
        week=2,
        home_team_id=users[0].id,
        away_team_id=users[2].id,
        home_score=110,
        away_score=70,
    )
    _add_completed_matchup(
        db,
        league_id=league.id,
        season=CURRENT_SEASON,
        week=3,
        home_team_id=users[1].id,
        away_team_id=users[2].id,
        home_score=95,
        away_score=60,
    )
    _add_completed_matchup(
        db,
        league_id=league.id,
        season=CURRENT_SEASON,
        week=1,
        home_team_id=users[3].id,
        away_team_id=users[4].id,
        home_score=80,
        away_score=60,
    )
    _add_completed_matchup(
        db,
        league_id=league.id,
        season=CURRENT_SEASON,
        week=2,
        home_team_id=users[5].id,
        away_team_id=users[3].id,
        home_score=90,
        away_score=70,
    )
    _add_completed_matchup(
        db,
        league_id=league.id,
        season=CURRENT_SEASON,
        week=3,
        home_team_id=users[4].id,
        away_team_id=users[5].id,
        home_score=85,
        away_score=80,
    )
    db.commit()

    generate_res = client.post('/playoffs/generate', json={'league_id': league.id, 'season': CURRENT_SEASON})
    assert generate_res.status_code == 200

    bracket_res = client.get(f'/playoffs/bracket?league_id={league.id}&season={CURRENT_SEASON}')
    assert bracket_res.status_code == 200
    body = bracket_res.json()

    championship = sorted(body['championship'], key=lambda match: match['match_id'])
    assert championship[0]['team_1_id'] == users[0].id
    assert championship[0]['team_1_seed'] == 1
    assert championship[1]['team_1_id'] == users[5].id
    assert championship[1]['team_1_seed'] == 2
    assert body['seeding_policy']['division_winners_top_seeds'] is True
    assert body['seeding_policy']['seed_source'] == 'division_winners_then_wildcards'
    assert body['seeding_policy']['division_winner_count'] == 2


def test_get_bracket_marks_historical_matches_fallback_when_snapshot_missing(client, api_db):
    db, _ = api_db
    league, users = make_league_with_users(db, num_users=4)
    league.settings = models.LeagueSettings(league_id=league.id, playoff_qualifiers=4, playoff_consolation=False)
    db.add(league.settings)
    db.commit()

    db.add(
        models.PlayoffMatch(
            league_id=league.id,
            season=2024,
            match_id='m1',
            round=1,
            team_1_id=users[0].id,
            team_2_id=users[3].id,
            team_1_seed=1,
            team_2_seed=4,
        )
    )
    db.commit()

    res = client.get(f'/playoffs/bracket?league_id={league.id}&season=2024')

    assert res.status_code == 200
    body = res.json()
    assert body['meta']['source'] == 'matches_fallback'
    assert body['meta']['is_historical'] is True
    assert body['meta']['is_partial'] is True
    assert body['meta']['warnings']
