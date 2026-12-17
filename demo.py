"""Datos sintéticos para probar scoring/ranking sin API key."""
import random
from datetime import date, timedelta
import config


def seed(conn, n_teams=12, players_per_team=14, seed_=7):
    rnd = random.Random(seed_)
    teams = [(1000 + i, f"Equipo {i+1}") for i in range(n_teams)]
    quality = {t[0]: rnd.uniform(-0.3, 0.5) for t in teams}
    squads = {t[0]: [(t[0] * 100 + j, f"Jugador {t[1][-2:].strip()}-{j+1}", rnd.uniform(-0.4, 0.6))
                     for j in range(players_per_team)] for t in teams}
    fid, day = 1, config.WINDOW_START + timedelta(days=14)
    comps = [39, 39, 39, 2, 45]
    rounds = {2: ["Group Stage - 1", "Quarter-finals", "Semi-finals", "Final"], 45: ["Round of 16", "Final"]}
    for _ in range(150):
        h, a = rnd.sample(teams, 2)
        lid = rnd.choice(comps)
        rnd_text = rnd.choice(rounds[lid]) if lid in rounds else f"Regular Season - {rnd.randint(1, 38)}"
        gh, ga = rnd.randint(0, 3), rnd.randint(0, 3)
        conn.execute("INSERT INTO fixtures(id,league_id,season,round,date,home_id,home_name,away_id,away_name,"
                     "home_goals,away_goals,status,players_fetched) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,1)",
                     (fid, lid, config.SEASON, rnd_text, day.isoformat() + "T20:00:00+00:00",
                      h[0], h[1], a[0], a[1], gh, ga, "FT"))
        for team, goals_for, goals_against in ((h, gh, ga), (a, ga, gh)):
            for pid, pname, skill in rnd.sample(squads[team[0]], 11):
                minutes = rnd.choice([90, 90, 90, 75, 60])
                rating = 6.6 + skill + quality[team[0]] + 0.2 * (goals_for - goals_against) + rnd.gauss(0, 0.5)
                conn.execute("INSERT INTO player_matches VALUES(?,?,?,?,?,?,?,?)",
                             (fid, pid, pname, team[0], team[1], minutes, round(max(4, min(10, rating)), 1), "M"))
        fid += 1
        day += timedelta(days=rnd.randint(1, 2))
    conn.commit()
