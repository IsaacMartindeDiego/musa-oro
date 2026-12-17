#!/usr/bin/env python3
"""Uso:
  python main.py fixtures                 # descarga calendario/resultados de la ventana
  python main.py players --max 90         # ratings por prioridad (1 petición/partido; reanudable)
  python main.py players --max-tier 2     # solo Mundial/Euro/Copa América, Champions y top-5
  python main.py rank --top 30 --json ranking.json [--weights pesos.json]
  python main.py check                    # verifica IDs y si cada liga ofrece ratings por jugador
  python main.py demo                     # BD sintética para probar sin API key
"""
import argparse
import json
from datetime import datetime, timezone
import config
import db
from elo import compute_elo
from scoring import compute_ranking


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "fixtures", "players", "rank", "demo"])
    ap.add_argument("--max", type=int, default=90, help="máx. peticiones de ratings por ejecución")
    ap.add_argument("--max-tier", type=int, default=None, help="players: solo niveles de prioridad <= N (1..4)")
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--json", help="exporta el ranking completo (con detalle por partido)")
    ap.add_argument("--weights", help="JSON con pesos que sobreescriben los de config.py")
    ap.add_argument("--json-top", type=int, default=150, help="jugadores incluidos en el JSON")
    ap.add_argument("--recent", type=int, default=None, help="fixtures: solo últimos N días (actualización diaria)")
    ap.add_argument("--db", default=None)
    a = ap.parse_args()
    conn = db.connect(a.db)

    if a.cmd == "check":
        from datetime import date
        from api import ApiFootball
        api = ApiFootball()
        for lid, c in config.COMPETITIONS.items():
            for season in config.seasons_for(c):
                if season > min(config.WINDOW_END.year, date.today().year) or season < config.WINDOW_START.year:
                    continue
                try:
                    res = api.leagues(lid, season)
                except RuntimeError as e:
                    print(f"[{lid}] {c['name']} {season}: {e}")
                    continue
                if not res:
                    print(f"[{lid}] {c['name']} {season}: NO existe esa temporada/ID")
                    continue
                r = res[0]
                cov = r["seasons"][0]["coverage"]["fixtures"].get("statistics_players")
                print(f"[{lid}] {c['name']} -> API: {r['league']['name']} ({r['country']['name']}) {season}: "
                      f"ratings por jugador {'SÍ' if cov else 'NO'}")
    elif a.cmd == "fixtures":
        from api import ApiFootball
        from ingest import ingest_fixtures
        ingest_fixtures(conn, ApiFootball(), recent_days=a.recent)
    elif a.cmd == "players":
        from api import ApiFootball
        from ingest import ingest_players
        ingest_players(conn, ApiFootball(), a.max, a.max_tier)
    elif a.cmd == "demo":
        import demo
        demo.seed(conn)
        print("BD de demo creada. Ahora: python main.py rank --db", a.db or config.DB_PATH)
    elif a.cmd == "rank":
        params = config.Params.from_json(a.weights) if a.weights else config.Params()
        if a.cmd == "rank":
            compute_elo(conn, params)
        ranking = compute_ranking(conn, params)
        print(f"{'#':>3} {'Jugador':<22}{'Equipo':<14}{'PJ':>4}{'Min':>6}{'Rating':>8}{'Puntos':>9}{'/90':>7}")
        for d in ranking[:a.top]:
            print(f"{d['rank']:>3} {d['name'][:21]:<22}{d['team'][:13]:<14}{d['matches']:>4}"
                  f"{d['minutes']:>6}{d['avg_rating']:>8}{d['score']:>9}{d['per90']:>7}")
        if a.json:
            with open(a.json, "w", encoding="utf-8") as f:
                json.dump({"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                           "ranking": ranking[:a.json_top]}, f, ensure_ascii=False, separators=(",", ":"))
            print("Exportado a", a.json)


if __name__ == "__main__":
    main()
