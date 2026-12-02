#!/usr/bin/env python3
"""Coleta incremental de estatísticas de times e jogadores para a bronze.

Fontes combinadas sem scraping frágil:
1. Big Balls Data (`pitchside`): estatísticas individuais por partida
   (gols, assistências, cartões, nota `rating`, chutes, passes, desarmes,
   minutos) das Top-5 ligas europeias (`epl`, `la_liga`, `serie_a`,
   `bundesliga`, `ligue_1`), de forma incremental por `match_id`.
2. Football-Data.org v4 (`/teams` e `/scorers?limit=500`): elencos
   completos, técnicos, jogos, gols, assistências e pênaltis das 10
   competições cobertas (incluindo Brasileirão e Champions League).
3. Fantasy Premier League (`bootstrap-static`): acumulado da temporada atual
   da EPL com `expected_goals`, `expected_assists`, `clean_sheets`,
   cartões e pontos.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx


SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from comum import carregar_ambiente  # noqa: E402


ROOT_DIR = SCRIPTS_DIR.parent
DEFAULT_DATA_DIR = ROOT_DIR / "data" / "bronze"
FPL_BOOTSTRAP_URL = "https://fantasy.premierleague.com/api/bootstrap-static/"
FDORG_BASE_URL = "https://api.football-data.org/v4"

# Slugs do Big Balls Data mapeados para os league_id da silver.
BBD_LEAGUES: tuple[tuple[str, str], ...] = (
    ("epl", "epl"),
    ("laliga", "la_liga"),
    ("seriea", "serie_a"),
    ("bundesliga", "bundesliga"),
    ("ligue1", "ligue_1"),
)

# Competições do plano gratuito do Football-Data.org v4.
FDORG_COMPETITIONS: tuple[tuple[str, str, str], ...] = (
    ("PL", "epl", "Premier League"),
    ("BSA", "brasileirao_serie_a", "Campeonato Brasileiro Série A"),
    ("PD", "la_liga", "La Liga"),
    ("BL1", "bundesliga", "Bundesliga"),
    ("SA", "serie_a", "Serie A"),
    ("FL1", "ligue_1", "Ligue 1"),
    ("DED", "eredivisie", "Eredivisie"),
    ("PPL", "primeira_liga", "Primeira Liga"),
    ("ELC", "championship", "Championship"),
    ("CL", "champions_league", "UEFA Champions League"),
)

BBD_MATCH_COLUMNS: tuple[str, ...] = (
    "bbd_match_id",
    "league_id",
    "season",
    "kickoff_utc",
    "round",
    "home_team_id",
    "home_team_name",
    "away_team_id",
    "away_team_name",
    "score_home",
    "score_away",
    "status",
)

BBD_PLAYER_STATS_COLUMNS: tuple[str, ...] = (
    "match_id",
    "league_id",
    "season",
    "kickoff_utc",
    "team_id",
    "team_name",
    "player_id",
    "player_name",
    "position",
    "jersey_number",
    "stats_json",
)

FPL_PLAYER_COLUMNS: tuple[str, ...] = (
    "season",
    "fpl_player_id",
    "web_name",
    "first_name",
    "second_name",
    "team_id_fpl",
    "team_code",
    "team_name",
    "team_short_name",
    "position",
    "minutes",
    "starts",
    "goals_scored",
    "assists",
    "yellow_cards",
    "red_cards",
    "clean_sheets",
    "goals_conceded",
    "saves",
    "penalties_saved",
    "penalties_missed",
    "expected_goals",
    "expected_assists",
    "expected_goal_involvements",
    "expected_goals_conceded",
    "ict_index",
    "influence",
    "creativity",
    "threat",
    "total_points",
    "bonus",
    "bps",
    "now_cost",
    "selected_by_percent",
)


def football_season(dt: datetime) -> int:
    """Ano de início da temporada europeia (ago-jul) usada pela silver."""
    return dt.year if dt.month >= 8 else dt.year - 1


def _to_str(val: Any) -> str:
    return "" if val is None else str(val)


def _opt_str(val: Any) -> str | None:
    return None if val is None else str(val)


def _opt_int(val: Any) -> int | None:
    if val is None or val == "":
        return None
    return int(val)


def _write_csv(
    path: Path,
    fieldnames: Sequence[str],
    rows: Iterable[dict[str, Any]],
) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _to_str(row.get(k)) for k in fieldnames})
            count += 1
    return count


def _load_existing_bbd_rows(
    csv_path: Path,
) -> tuple[list[dict[str, str]], set[str]]:
    if not csv_path.is_file():
        return [], set()
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    seen = {r["match_id"] for r in rows if r.get("match_id")}
    return rows, seen


def load_seen_ids_file(path: Path | None) -> set[str]:
    """Lê IDs de partidas já armazenados (um por linha)."""
    if path is None or not path.is_file():
        return set()
    return {
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def list_bbd_season_matches(
    client: Any,
    league_slug: str,
    since_date: str,
    *,
    page_size: int = 200,
) -> list[Any]:
    """Pagina partidas encerradas da temporada regular desde `since_date`."""
    collected: list[Any] = []
    offset = 0
    while True:
        page = list(
            client.stored.matches(
                league=league_slug,
                status="finished",
                sort="desc",
                limit=page_size,
                offset=offset,
            )
        )
        if not page:
            break
        reached_older = False
        for match in page:
            kickoff = getattr(match, "kickoff_utc", None)
            if kickoff is None:
                continue
            day = kickoff.astimezone(UTC).strftime("%Y-%m-%d")
            if day < since_date:
                reached_older = True
                continue
            round_name = getattr(match, "round", None) or ""
            if round_name.startswith("Regular Season"):
                collected.append(match)
        if len(page) < page_size or reached_older:
            break
        offset += page_size
    return collected


def _match_to_row(match: Any, league_id: str) -> dict[str, Any]:
    kickoff = match.kickoff_utc.astimezone(UTC)
    score = getattr(match, "score", None)
    return {
        "bbd_match_id": match.id,
        "league_id": league_id,
        "season": football_season(kickoff),
        "kickoff_utc": kickoff.isoformat().replace("+00:00", "Z"),
        "round": getattr(match, "round", None),
        "home_team_id": match.home.id,
        "home_team_name": match.home.name,
        "away_team_id": match.away.id,
        "away_team_name": match.away.name,
        "score_home": getattr(score, "home", None),
        "score_away": getattr(score, "away", None),
        "status": getattr(match, "status", None),
    }


def _extract_player_rows(
    match_row: dict[str, Any],
    stats_payload: dict[str, Any],
) -> list[dict[str, Any]]:
    extracted: list[dict[str, Any]] = []
    for p in stats_payload.get("players", []):
        player_id = p.get("id")
        if not player_id:
            continue
        stats_json = json.dumps(p.get("stats") or {}, ensure_ascii=False)
        extracted.append(
            {
                "match_id": match_row["bbd_match_id"],
                "league_id": match_row["league_id"],
                "season": match_row["season"],
                "kickoff_utc": match_row["kickoff_utc"],
                "team_id": p.get("team_id"),
                "team_name": p.get("team_name"),
                "player_id": player_id,
                "player_name": p.get("name"),
                "position": p.get("position"),
                "jersey_number": p.get("jersey_number"),
                "stats_json": stats_json,
            }
        )
    return extracted


def _merge_player_rows(
    existing: Sequence[dict[str, Any]],
    incoming: Sequence[dict[str, Any]],
) -> list[dict[str, Any]]:
    merged: dict[tuple[str, str, str], dict[str, Any]] = {}
    for row in [*existing, *incoming]:
        key = (
            _to_str(row.get("match_id")),
            _to_str(row.get("team_id")),
            _to_str(row.get("player_id")),
        )
        merged[key] = row
    return list(merged.values())


def fetch_bbd_stats(
    client: Any,
    data_dir: Path,
    *,
    since_date: str = "2026-08-01",
    seen_ids: set[str] | None = None,
    max_stats_requests: int = 600,
    sleep_s: float = 0.0,
) -> dict[str, int]:
    """Coleta partidas e player stats incrementais no Big Balls Data."""
    print("\n=== [1/3] Coletando Big Balls Data (Top-5 ligas europeias) ===")
    external_seen = set(seen_ids or ())
    match_rows: list[dict[str, Any]] = []
    per_league: list[
        tuple[str, Path, list[dict[str, str]], list[dict[str, Any]]]
    ] = []

    for slug, league_id in BBD_LEAGUES:
        matches = list_bbd_season_matches(client, slug, since_date)
        rows = [_match_to_row(m, league_id) for m in matches]
        match_rows.extend(rows)

        out_csv = (
            data_dir
            / "bbd_player_match_stats"
            / f"league={league_id}"
            / "player_match_stats.csv"
        )
        existing_rows, local_seen = _load_existing_bbd_rows(out_csv)
        known = local_seen | external_seen
        pending = [r for r in rows if r["bbd_match_id"] not in known]
        per_league.append((league_id, out_csv, existing_rows, pending))
        print(
            f"  • {league_id}: {len(rows)} jogos da temporada, "
            f"{len(pending)} pendentes de stats"
        )

    matches_csv = data_dir / "bbd_matches_recent" / "matches.csv"
    _write_csv(matches_csv, BBD_MATCH_COLUMNS, match_rows)

    fetched_games = 0
    failed_games = 0
    total_player_rows = 0
    remaining_budget = max_stats_requests

    for league_id, out_csv, existing_rows, pending in per_league:
        new_rows: list[dict[str, Any]] = []
        for match_row in pending:
            if remaining_budget <= 0:
                break
            remaining_budget -= 1
            try:
                payload = client.stored.stats(match_row["bbd_match_id"])
            except Exception as exc:
                failed_games += 1
                print(
                    f"  ✗ Falha em {league_id} ({match_row['bbd_match_id']}): "
                    f"{exc}"
                )
                continue
            extracted = _extract_player_rows(match_row, payload)
            if extracted:
                new_rows.extend(extracted)
                fetched_games += 1
            if sleep_s > 0:
                time.sleep(sleep_s)

        merged = _merge_player_rows(existing_rows, new_rows)
        written = _write_csv(out_csv, BBD_PLAYER_STATS_COLUMNS, merged)
        total_player_rows += written
        print(
            f"  ✓ {league_id}: +{len(new_rows)} registros de jogadores "
            f"(total salvo: {written})"
        )

    return {
        "matches": len(match_rows),
        "fetched_games": fetched_games,
        "player_rows": total_player_rows,
        "failed_games": failed_games,
    }


def _fdorg_get(
    client: httpx.Client,
    url: str,
    headers: dict[str, str],
    *,
    retry_sleep: float = 61.0,
) -> dict[str, Any] | None:
    resp = client.get(url, headers=headers, timeout=30.0)
    if resp.status_code == 429:
        print(f"  ⚠ Rate limit em {url}. Aguardando {int(retry_sleep)}s...")
        time.sleep(retry_sleep)
        resp = client.get(url, headers=headers, timeout=30.0)
    if resp.status_code != 200:
        print(f"  ✗ HTTP {resp.status_code} em {url}")
        return None
    return resp.json()


def _write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            count += 1
    return count


def fetch_fdorg_stats(
    client: httpx.Client,
    api_key: str,
    data_dir: Path,
    *,
    rate_sleep: float = 6.5,
    retry_sleep: float = 61.0,
) -> dict[str, int]:
    """Coleta elencos (/teams) e artilheiros (/scorers) nas 10 ligas FDOrg."""
    print("\n=== [2/3] Coletando Football-Data.org (Elencos & Artilharia) ===")
    if not api_key:
        print("  ✗ FOOTBALLDATA_API_KEY ausente.")
        return {"teams": 0, "scorers": 0, "errors": len(FDORG_COMPETITIONS)}

    headers = {"X-Auth-Token": api_key, "User-Agent": "FootaToota/0.1"}
    total_teams = 0
    total_scorers = 0
    errors = 0

    calls = len(FDORG_COMPETITIONS) * 2
    call_idx = 0

    for code, league_id, name in FDORG_COMPETITIONS:
        teams_url = f"{FDORG_BASE_URL}/competitions/{code}/teams"
        teams_payload = _fdorg_get(
            client, teams_url, headers, retry_sleep=retry_sleep
        )
        call_idx += 1
        if teams_payload is not None:
            season_start = (teams_payload.get("season") or {}).get("startDate")
            team_records = [
                {
                    "_competition_code": code,
                    "_league_id": league_id,
                    "_season_start": _opt_str(season_start),
                    "team_id": _opt_str(t.get("id")),
                    "team_name": _opt_str(t.get("name")),
                    "short_name": _opt_str(t.get("shortName")),
                    "tla": _opt_str(t.get("tla")),
                    "crest": _opt_str(t.get("crest")),
                    "coach": t.get("coach"),
                    "squad": t.get("squad") or [],
                    "last_updated": _opt_str(t.get("lastUpdated")),
                }
                for t in teams_payload.get("teams", [])
            ]
            out_teams = (
                data_dir
                / "fdorg_squads"
                / f"competition={code}"
                / "teams.jsonl"
            )
            n_teams = _write_jsonl(out_teams, team_records)
            total_teams += n_teams
        else:
            n_teams = 0
            errors += 1

        if call_idx < calls and rate_sleep > 0:
            time.sleep(rate_sleep)

        scorers_url = f"{FDORG_BASE_URL}/competitions/{code}/scorers?limit=500"
        scorers_payload = _fdorg_get(
            client, scorers_url, headers, retry_sleep=retry_sleep
        )
        call_idx += 1
        if scorers_payload is not None:
            season_start = (scorers_payload.get("season") or {}).get(
                "startDate"
            )
            scorer_records = [
                {
                    "_competition_code": code,
                    "_league_id": league_id,
                    "_season_start": _opt_str(season_start),
                    "player": s.get("player"),
                    "team": s.get("team"),
                    "played_matches": _opt_int(s.get("playedMatches")),
                    "goals": _opt_int(s.get("goals")),
                    "assists": _opt_int(s.get("assists")),
                    "penalties": _opt_int(s.get("penalties")),
                }
                for s in scorers_payload.get("scorers", [])
            ]
            out_scorers = (
                data_dir
                / "fdorg_scorers"
                / f"competition={code}"
                / "scorers.jsonl"
            )
            n_scorers = _write_jsonl(out_scorers, scorer_records)
            total_scorers += n_scorers
        else:
            n_scorers = 0
            errors += 1

        print(f"  ✓ {name} ({code}): {n_teams} times, {n_scorers} scorers")
        if call_idx < calls and rate_sleep > 0:
            time.sleep(rate_sleep)

    return {"teams": total_teams, "scorers": total_scorers, "errors": errors}


def _fpl_season_from_payload(payload: dict[str, Any]) -> int:
    for ev in payload.get("events", []):
        deadline = ev.get("deadline_time")
        if deadline:
            dt = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
            return football_season(dt)
    return football_season(datetime.now(UTC))


def fetch_fpl_season_players(
    client: httpx.Client,
    data_dir: Path,
    *,
    url: str = FPL_BOOTSTRAP_URL,
) -> int:
    """Coleta acumulado da temporada atual da Premier League (FPL API)."""
    print("\n=== [3/3] Coletando Fantasy Premier League (Temporada atual) ===")
    resp = client.get(
        url,
        headers={"User-Agent": "FootaToota/0.1"},
        timeout=30.0,
        follow_redirects=True,
    )
    resp.raise_for_status()
    payload = resp.json()

    season = _fpl_season_from_payload(payload)
    teams = {t["id"]: t for t in payload.get("teams", [])}
    pos_map = {
        et["id"]: et.get("singular_name_short")
        for et in payload.get("element_types", [])
    }

    rows: list[dict[str, Any]] = []
    for el in payload.get("elements", []):
        team = teams.get(el.get("team"), {})
        rows.append(
            {
                "season": season,
                "fpl_player_id": el.get("id"),
                "web_name": el.get("web_name"),
                "first_name": el.get("first_name"),
                "second_name": el.get("second_name"),
                "team_id_fpl": el.get("team"),
                "team_code": team.get("code"),
                "team_name": team.get("name"),
                "team_short_name": team.get("short_name"),
                "position": pos_map.get(el.get("element_type")),
                "minutes": el.get("minutes"),
                "starts": el.get("starts"),
                "goals_scored": el.get("goals_scored"),
                "assists": el.get("assists"),
                "yellow_cards": el.get("yellow_cards"),
                "red_cards": el.get("red_cards"),
                "clean_sheets": el.get("clean_sheets"),
                "goals_conceded": el.get("goals_conceded"),
                "saves": el.get("saves"),
                "penalties_saved": el.get("penalties_saved"),
                "penalties_missed": el.get("penalties_missed"),
                "expected_goals": el.get("expected_goals"),
                "expected_assists": el.get("expected_assists"),
                "expected_goal_involvements": el.get(
                    "expected_goal_involvements"
                ),
                "expected_goals_conceded": el.get("expected_goals_conceded"),
                "ict_index": el.get("ict_index"),
                "influence": el.get("influence"),
                "creativity": el.get("creativity"),
                "threat": el.get("threat"),
                "total_points": el.get("total_points"),
                "bonus": el.get("bonus"),
                "bps": el.get("bps"),
                "now_cost": el.get("now_cost"),
                "selected_by_percent": el.get("selected_by_percent"),
            }
        )

    out_file = data_dir / "fpl_season_players" / "players.csv"
    written = _write_csv(out_file, FPL_PLAYER_COLUMNS, rows)
    print(f"  ✓ FPL temporada {season}: {written} jogadores salvos")
    return written


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Coleta estatísticas de times e jogadores para a bronze.",
    )
    parser.add_argument(
        "--sources",
        default="bbd,fdorg,fpl",
        help="Fontes separadas por vírgula: bbd, fdorg, fpl.",
    )
    parser.add_argument(
        "--since",
        default="2026-08-01",
        help="Data mínima (YYYY-MM-DD) para jogos do Big Balls Data.",
    )
    parser.add_argument(
        "--max-bbd-stats",
        type=int,
        default=600,
        help="Teto de chamadas de /stored/stats por execução.",
    )
    parser.add_argument(
        "--seen-ids-file",
        type=Path,
        default=None,
        help="Arquivo com match_ids já existentes na bronze estática.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Pasta local de saída da bronze.",
    )
    args = parser.parse_args(argv)

    env = carregar_ambiente()
    sources = {s.strip().lower() for s in args.sources.split(",") if s.strip()}
    exit_code = 0

    if "bbd" in sources:
        bbd_key = env.get("BIGBALLSDATA_API_KEY", "").strip()
        if not bbd_key:
            print("  ✗ BIGBALLSDATA_API_KEY ausente.", file=sys.stderr)
            exit_code = 1
        else:
            from pitchside import Pitchside

            seen_ids = load_seen_ids_file(args.seen_ids_file)
            client = Pitchside(api_key=bbd_key, timeout=30.0)
            summary = fetch_bbd_stats(
                client,
                args.data_dir,
                since_date=args.since,
                seen_ids=seen_ids,
                max_stats_requests=args.max_bbd_stats,
            )
            if summary["matches"] == 0 or (
                summary["failed_games"] > 0 and summary["fetched_games"] == 0
            ):
                print("  ✗ Falha na coleta do Big Balls Data.", file=sys.stderr)
                exit_code = 1

    with httpx.Client() as http_client:
        if "fdorg" in sources:
            fdorg_res = fetch_fdorg_stats(
                http_client,
                env.get("FOOTBALLDATA_API_KEY", "").strip(),
                args.data_dir,
            )
            if fdorg_res["teams"] == 0 or fdorg_res["scorers"] == 0:
                print(
                    "  ✗ Coleta Football-Data.org incompleta.",
                    file=sys.stderr,
                )
                exit_code = 1

        if "fpl" in sources:
            try:
                fpl_count = fetch_fpl_season_players(http_client, args.data_dir)
                if fpl_count == 0:
                    exit_code = 1
            except Exception as exc:
                print(f"  ✗ Falha ao coletar FPL: {exc}", file=sys.stderr)
                exit_code = 1

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
