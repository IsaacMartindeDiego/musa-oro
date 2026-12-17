"""aporte = (rating - base) * (min/90) * peso_competicion * peso_fase * peso_rival"""
import config


def rival_weight(elo, p):
    if elo is None:
        return 1.0
    return max(p.rival_min, min(p.rival_max, 1 + (elo - p.elo_base) / p.rival_scale))


def compute_ranking(conn, params=None, since=None, until=None):
    p = params or config.Params()
    since = since or config.WINDOW_START.isoformat()
    until = until or config.WINDOW_END.isoformat() + "T23:59:59"
    rows = conn.execute(
        """SELECT pm.*, f.league_id, f.round, f.date, f.home_id, f.home_elo, f.away_elo
           FROM player_matches pm JOIN fixtures f ON f.id = pm.fixture_id
           WHERE f.date >= ? AND f.date <= ? AND pm.minutes >= ?
           ORDER BY f.date""", (since, until, p.min_minutes_match)).fetchall()
    players = {}
    for r in rows:
        rival_elo = r["away_elo"] if r["team_id"] == r["home_id"] else r["home_elo"]
        w_comp = p.comp_weights.get(r["league_id"], 1.0)
        w_stage = p.stage_weight(r["round"])
        w_rival = rival_weight(rival_elo, p)
        aporte = (r["rating"] - p.baseline) * (r["minutes"] / 90) * w_comp * w_stage * w_rival
        d = players.setdefault(r["player_id"], dict(
            player_id=r["player_id"], name=r["player_name"], team=r["team_name"],
            matches=0, minutes=0, score=0.0, rating_sum=0.0, log=[]))
        d["team"] = r["team_name"]  # el último (orden cronológico)
        d["matches"] += 1
        d["minutes"] += r["minutes"]
        d["score"] += aporte
        d["rating_sum"] += r["rating"]
        d["log"].append(dict(fixture_id=r["fixture_id"], date=r["date"], league_id=r["league_id"],
                             rating=r["rating"], minutes=r["minutes"],
                             weights=[w_comp, w_stage, round(w_rival, 3)], aporte=round(aporte, 3)))
    out = []
    for d in players.values():
        if d["minutes"] < p.min_minutes_total:
            continue
        d["avg_rating"] = round(d["rating_sum"] / d["matches"], 2)
        d["per90"] = round(d["score"] / (d["minutes"] / 90), 3)
        d["score"] = round(d["score"], 2)
        del d["rating_sum"]
        out.append(d)
    out.sort(key=lambda d: d["score"], reverse=True)
    for i, d in enumerate(out, 1):
        d["rank"] = i
    return out
