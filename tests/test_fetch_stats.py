"""Testes do coletor incremental de estatísticas (scripts/fetch_stats.py)."""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx


RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
_spec = importlib.util.spec_from_file_location(
    "fetch_stats", RAIZ / "scripts" / "fetch_stats.py"
)
assert _spec is not None and _spec.loader is not None
fs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fs)


def _fake_match(
    mid: str,
    dt: datetime,
    round_name: str | None = "Regular Season - 10",
    home: tuple[str, str] = ("t1", "Arsenal"),
    away: tuple[str, str] = ("t2", "Chelsea"),
    score: tuple[int, int] = (2, 1),
):
    return SimpleNamespace(
        id=mid,
        kickoff_utc=dt,
        round=round_name,
        home=SimpleNamespace(id=home[0], name=home[1]),
        away=SimpleNamespace(id=away[0], name=away[1]),
        score=SimpleNamespace(home=score[0], away=score[1]),
        status="finished",
    )


class _FakeStored:
    def __init__(self, matches_by_league, stats_by_match):
        self.matches_by_league = matches_by_league
        self.stats_by_match = stats_by_match
        self.stats_calls: list[str] = []

    def matches(self, *, league, status, sort, limit, offset):
        items = self.matches_by_league.get(league, [])
        return items[offset : offset + limit]

    def stats(self, match_id):
        self.stats_calls.append(match_id)
        val = self.stats_by_match[match_id]
        if isinstance(val, Exception):
            raise val
        return val


def test_bbd_incremental_respeita_seen_e_cota_e_preserva_historico(tmp_path):
    epl_csv = (
        tmp_path
        / "bbd_player_match_stats"
        / "league=epl"
        / "player_match_stats.csv"
    )
    fs._write_csv(
        epl_csv,
        fs.BBD_PLAYER_STATS_COLUMNS,
        [
            {
                "match_id": "m-old",
                "league_id": "epl",
                "season": 2026,
                "kickoff_utc": "2026-09-20T15:00:00Z",
                "team_id": "t1",
                "team_name": "Arsenal",
                "player_id": "p1",
                "player_name": "B. Saka",
                "position": "Winger",
                "jersey_number": "7",
                "stats_json": '{"goals": {"value": "1"}}',
            }
        ],
    )

    dt_recent = datetime(2026, 11, 8, 15, 0, tzinfo=UTC)
    dt_old_season = datetime(2026, 5, 10, 15, 0, tzinfo=UTC)
    matches = {
        "epl": [
            _fake_match("m-static", dt_recent),
            _fake_match("m-old", dt_recent),
            _fake_match("m-new", dt_recent),
            _fake_match("m-prev", dt_old_season),
        ],
        "laliga": [
            _fake_match("m-cup", dt_recent, round_name=None),
            _fake_match("m-la", dt_recent, round_name="Regular Season - 12"),
        ],
    }
    stats = {
        "m-new": {
            "players": [
                {
                    "id": "p2",
                    "name": "M. Odegaard",
                    "position": "Midfielder",
                    "jersey_number": "8",
                    "team_id": "t1",
                    "team_name": "Arsenal",
                    "stats": {
                        "goals": {"value": "1"},
                        "rating": {"value": "8.4"},
                    },
                }
            ]
        },
        "m-la": {
            "players": [
                {
                    "id": "p3",
                    "name": "L. Yamal",
                    "position": "Striker",
                    "jersey_number": "19",
                    "team_id": "t9",
                    "team_name": "Barcelona",
                    "stats": {"assists": {"value": "2"}},
                }
            ]
        },
    }
    client = SimpleNamespace(stored=_FakeStored(matches, stats))

    res = fs.fetch_bbd_stats(
        client,
        tmp_path,
        since_date="2026-08-01",
        seen_ids={"m-static"},
        max_stats_requests=1,
    )

    assert client.stored.stats_calls == ["m-new"]
    assert res["fetched_games"] == 1
    assert res["matches"] == 4  # 3 da EPL >= aug + 1 da La Liga (sem copa)

    with epl_csv.open(encoding="utf-8") as f:
        epl_rows = list(csv.DictReader(f))
    assert [r["match_id"] for r in epl_rows] == ["m-old", "m-new"]
    assert json.loads(epl_rows[1]["stats_json"])["rating"]["value"] == "8.4"


def test_fdorg_squads_e_scorers_com_retry_429(tmp_path):
    calls: dict[str, int] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        calls[path] = calls.get(path, 0) + 1
        if path.endswith("/competitions/BSA/teams") and calls[path] == 1:
            return httpx.Response(429)
        if path.endswith("/teams"):
            code = path.split("/")[-2]
            return httpx.Response(
                200,
                json={
                    "season": {"startDate": "2026-01-28"},
                    "teams": [
                        {
                            "id": 1769,
                            "name": f"Club {code}",
                            "shortName": code,
                            "tla": code[:3],
                            "crest": "https://img",
                            "coach": {"name": "Abel"},
                            "squad": [{"id": 10, "name": "Dudu"}],
                            "lastUpdated": "2026-11-16T00:00:00Z",
                        }
                    ],
                },
            )
        return httpx.Response(
            200,
            json={
                "season": {"startDate": "2026-08-15"},
                "scorers": [
                    {
                        "player": {"id": 99, "name": "Pedro"},
                        "team": {"id": 1783, "name": "Flamengo"},
                        "playedMatches": 20,
                        "goals": 15,
                        "assists": 4,
                        "penalties": 3,
                    }
                ],
            },
        )

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        res = fs.fetch_fdorg_stats(
            client,
            "tok",
            tmp_path,
            rate_sleep=0.0,
            retry_sleep=0.0,
        )

    assert res == {"teams": 10, "scorers": 10, "errors": 0}
    assert calls["/v4/competitions/BSA/teams"] == 2
    bsa_team = json.loads(
        (
            tmp_path / "fdorg_squads" / "competition=BSA" / "teams.jsonl"
        ).read_text(encoding="utf-8")
    )
    assert bsa_team["_league_id"] == "brasileirao_serie_a"
    assert bsa_team["team_id"] == "1769"
    assert bsa_team["squad"] == [{"id": 10, "name": "Dudu"}]


def test_fpl_season_players_extrai_temporada_e_times(tmp_path):
    payload = {
        "events": [{"deadline_time": "2026-08-14T17:30:00Z"}],
        "teams": [{"id": 1, "code": 3, "name": "Arsenal", "short_name": "ARS"}],
        "element_types": [{"id": 3, "singular_name_short": "MID"}],
        "elements": [
            {
                "id": 7,
                "web_name": "Saka",
                "first_name": "Bukayo",
                "second_name": "Saka",
                "team": 1,
                "element_type": 3,
                "minutes": 900,
                "starts": 10,
                "goals_scored": 6,
                "assists": 5,
                "yellow_cards": 2,
                "red_cards": 0,
                "clean_sheets": 4,
                "goals_conceded": 7,
                "saves": 0,
                "penalties_saved": 0,
                "penalties_missed": 0,
                "expected_goals": "4.85",
                "expected_assists": "3.90",
                "expected_goal_involvements": "8.75",
                "expected_goals_conceded": "6.50",
                "ict_index": "110.2",
                "influence": "300.0",
                "creativity": "400.0",
                "threat": "350.0",
                "total_points": 82,
                "bonus": 11,
                "bps": 280,
                "now_cost": 102,
                "selected_by_percent": "42.5",
            }
        ],
    }

    transport = httpx.MockTransport(
        lambda req: httpx.Response(200, json=payload)
    )
    with httpx.Client(transport=transport) as client:
        n = fs.fetch_fpl_season_players(client, tmp_path)

    assert n == 1
    csv_path = tmp_path / "fpl_season_players" / "players.csv"
    with csv_path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert rows[0]["season"] == "2026"
    assert rows[0]["team_short_name"] == "ARS"
    assert rows[0]["position"] == "MID"
    assert rows[0]["expected_goals"] == "4.85"
