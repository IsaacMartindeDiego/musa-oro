"""Descarga partidos y ratings. Es reanudable: no repite lo ya guardado."""
from datetime import date, timedelta
import config
from api import ApiFootball, QuotaExceeded

FINISHED = {"FT", "AET", "PEN"}


def ingest_fixtures(conn, api, competitions=None, recent_days=None):
    n = 0
    d_from, d_to = config.WINDOW_START, min(config.WINDOW_END, date.today())
    if recent_days:  # actualización diaria: solo lo reciente (ahorra cuota)
        d_from = max(d_from, date.today() - timedelta(days=recent_days))
    for lid, c in config.COMPETITIONS.items():
        if competitions and lid not in competitions:
            continue
        items = []
        for season in config.seasons_for(c):
            if season > d_to.year:  # temporada futura: no hay nada que pedir
                continue
            items += [(season, it) for it in api.fixtures(lid, season, d_from.isoformat(), d_to.isoformat())]
        for season, it in items:
            f, t, g = it["fixture"], it["teams"], it["goals"]
            conn.execute(
                """INSERT INTO fixtures(id,league_id,season,round,date,home_id,home_name,away_id,away_name,
                                        home_goals,away_goals,status)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET status=excluded.status,
                        home_goals=excluded.home_goals, away_goals=excluded.away_goals, date=excluded.date""",
                (f["id"], lid, season, it["league"].get("round"), f["date"],
                 t["home"]["id"], t["home"]["name"], t["away"]["id"], t["away"]["name"],
                 g["home"], g["away"], f["status"]["short"]))
            n += 1
        conn.commit()
        print(f"{c['name']}: {len(items)} partidos")
    return n


def ingest_players(conn, api, max_requests=90):
    rows = conn.execute(
        "SELECT id FROM fixtures WHERE players_fetched=0 AND status IN ('FT','AET','PEN') ORDER BY date"
    ).fetchall()
    print(f"Pendientes: {len(rows)} partidos (máx. {max_requests} peticiones en esta pasada)")
    done = 0
    try:
        for row in rows[:max_requests]:
            fid = row["id"]
            for team in api.fixture_players(fid):
                tid, tname = team["team"]["id"], team["team"]["name"]
                for p in team["players"]:
                    st = (p.get("statistics") or [{}])[0].get("games", {})
                    minutes, rating = st.get("minutes"), st.get("rating")
                    if not minutes or not rating:
                        continue
                    conn.execute(
                        "INSERT OR REPLACE INTO player_matches VALUES(?,?,?,?,?,?,?,?)",
                        (fid, p["player"]["id"], p["player"]["name"], tid, tname,
                         int(minutes), float(rating), st.get("position")))
            conn.execute("UPDATE fixtures SET players_fetched=1 WHERE id=?", (fid,))
            conn.commit()
            done += 1
    except QuotaExceeded as e:
        print("Cuota diaria agotada:", e)
    print(f"Procesados {done} partidos")
