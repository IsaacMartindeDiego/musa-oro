"""Configuración y pesos del modelo. Todo lo "opinable" vive aquí (o en un JSON de pesos)."""
import json
import os
from dataclasses import dataclass, field
from datetime import date

API_KEY = os.getenv("APIFOOTBALL_KEY", "")
API_BASE = "https://v3.football.api-sports.io"
DB_PATH = os.getenv("BALON_DB", "balon.db")

# Ventana temporal que cuenta para el ranking.
# Se puede cambiar sin editar el código: BALON_WINDOW_START=2023-08-01 BALON_WINDOW_END=2024-07-31
# Para la edición 2026 (incluye el Mundial): date(2025, 8, 1) -> date(2026, 7, 31) y SEASON = 2025.
WINDOW_START = date.fromisoformat(os.getenv("BALON_WINDOW_START", "2026-08-01"))
WINDOW_END = date.fromisoformat(os.getenv("BALON_WINDOW_END", "2027-07-31"))
SEASON = WINDOW_START.year  # parámetro "season" de API-Football para competiciones de clubes

# id de liga en API-Football (verifícalos con GET /leagues).
# season=None -> usa SEASON; seasons=[...] -> años de cada edición del torneo.
# weight = peso de la competición; neutral = sin ventaja de local en el Elo.
COMPETITIONS = {
    # Selecciones
    1:   dict(name="Mundial",             seasons=[2026, 2030], weight=1.5, neutral=True),
    4:   dict(name="Eurocopa",            seasons=[2024, 2028], weight=1.3, neutral=True),
    9:   dict(name="Copa América",        seasons=[2024, 2028], weight=1.3, neutral=True),
    5:   dict(name="Nations League",      season=None, weight=0.8, neutral=False),
    # Europa de clubes
    2:   dict(name="Champions League",    season=None, weight=1.4, neutral=False),
    3:   dict(name="Europa League",       season=None, weight=0.9, neutral=False),
    848: dict(name="Conference League",   season=None, weight=0.8, neutral=False),
    # Ligas top-5
    39:  dict(name="Premier League",      season=None, weight=1.0, neutral=False),
    140: dict(name="La Liga",             season=None, weight=1.0, neutral=False),
    135: dict(name="Serie A",             season=None, weight=1.0, neutral=False),
    78:  dict(name="Bundesliga",          season=None, weight=1.0, neutral=False),
    61:  dict(name="Ligue 1",             season=None, weight=1.0, neutral=False),
    # Otras ligas (pesos orientativos: ajústalos a tu criterio)
    94:  dict(name="Primeira Liga",       season=None, weight=0.8, neutral=False),
    128: dict(name="Liga Profesional AR", season=None, weight=0.7, neutral=False, calendar_year=True),
    71:  dict(name="Brasileirão Série A", season=None, weight=0.7, neutral=False, calendar_year=True),
    307: dict(name="Saudi Pro League",    season=None, weight=0.6, neutral=False),
    253: dict(name="MLS",                 season=None, weight=0.6, neutral=False, calendar_year=True),
    # Copas nacionales
    45:  dict(name="FA Cup",              season=None, weight=0.7, neutral=False),
    143: dict(name="Copa del Rey",        season=None, weight=0.7, neutral=False),
    137: dict(name="Coppa Italia",        season=None, weight=0.7, neutral=False),
    81:  dict(name="DFB Pokal",           season=None, weight=0.7, neutral=False),
    66:  dict(name="Coupe de France",     season=None, weight=0.7, neutral=False),
}

# Orden de descarga de ratings (1 = primero). Lo no listado va en el nivel PRIORITY_DEFAULT.
PRIORITY = {
    1: 1, 4: 1, 9: 1,                                  # Mundial, Eurocopa, Copa América
    2: 2, 39: 2, 140: 2, 135: 2, 78: 2, 61: 2,         # Champions y top-5
    3: 3, 5: 3, 94: 3, 848: 3,                         # Europa League, Nations, Portugal, Conference
}
PRIORITY_DEFAULT = 4                                   # Argentina, Brasil, Arabia, MLS, copas nacionales


def seasons_for(c):
    """Temporadas de API-Football a pedir. Las ligas de año natural cruzan dos años dentro de la ventana."""
    if c.get("calendar_year"):
        return sorted({WINDOW_START.year, WINDOW_END.year})
    if c.get("seasons"):
        return c["seasons"]
    return [c.get("season") or SEASON]


# Se busca en el texto de la ronda (minúsculas); gana la primera coincidencia.
STAGE_RULES = [
    ("3rd place", 1.0),
    ("semi", 1.3),
    ("quarter", 1.2),
    ("round of 16", 1.1),
    ("8th finals", 1.1),
    ("play-off", 1.1),
    ("final", 1.5),
]


@dataclass
class Params:
    baseline: float = 6.5            # rating "neutro": por debajo resta, por encima suma
    min_minutes_match: int = 15      # ignora cameos (rating poco fiable)
    min_minutes_total: int = 900     # mínimo para aparecer en el ranking
    comp_weights: dict = field(default_factory=lambda: {k: v["weight"] for k, v in COMPETITIONS.items()})
    stage_rules: list = field(default_factory=lambda: list(STAGE_RULES))
    default_stage_weight: float = 1.0
    elo_base: float = 1500.0
    rival_scale: float = 1000.0      # peso_rival = 1 + (elo_rival - 1500)/scale
    rival_min: float = 0.85
    rival_max: float = 1.20
    elo_k: float = 30.0
    elo_home_adv: float = 60.0

    @classmethod
    def from_json(cls, path):
        p = cls()
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if "comp_weights" in data:
            p.comp_weights.update({int(k): v for k, v in data.pop("comp_weights").items()})
        if "stage_rules" in data:
            p.stage_rules = [tuple(x) for x in data.pop("stage_rules")]
        for k, v in data.items():
            if not hasattr(p, k):
                raise ValueError(f"Parámetro desconocido: {k}")
            setattr(p, k, v)
        return p

    def stage_weight(self, round_text):
        r = (round_text or "").lower()
        for key, w in self.stage_rules:
            if key in r:
                return w
        return self.default_stage_weight
