"""Elo propio calculado con los resultados de la BD. Guarda el Elo PREVIO al partido de cada equipo."""
import math
import config


def compute_elo(conn, params=None):
    p = params or config.Params()
    neutral = {k: v["neutral"] for k, v in config.COMPETITIONS.items()}
    elo = {}
    rows = conn.execute(
        "SELECT * FROM fixtures WHERE status IN ('FT','AET','PEN') AND home_goals IS NOT NULL ORDER BY date, id"
    ).fetchall()
    for r in rows:
        h, a = elo.get(r["home_id"], p.elo_base), elo.get(r["away_id"], p.elo_base)
        conn.execute("UPDATE fixtures SET home_elo=?, away_elo=? WHERE id=?", (h, a, r["id"]))
        adv = 0.0 if neutral.get(r["league_id"]) else p.elo_home_adv
        exp_h = 1 / (1 + 10 ** (-(h + adv - a) / 400))
        gh, ga = r["home_goals"], r["away_goals"]
        res = 1.0 if gh > ga else 0.5 if gh == ga else 0.0
        gd = abs(gh - ga)
        mult = 1.0 if gd <= 1 else 1.5 if gd == 2 else (11 + gd) / 8
        delta = p.elo_k * mult * (res - exp_h)
        elo[r["home_id"]], elo[r["away_id"]] = h + delta, a - delta
    conn.commit()
    return len(rows)
