"""Cliente mínimo de API-Football (v3) con control de cuota."""
import time
import requests
import config


class QuotaExceeded(Exception):
    pass


class ApiFootball:
    def __init__(self, key=None):
        self.key = key or config.API_KEY
        if not self.key:
            raise SystemExit("Falta la variable de entorno APIFOOTBALL_KEY")
        self.s = requests.Session()
        self.s.headers["x-apisports-key"] = self.key
        self.requests_made = 0

    def get(self, path, **params):
        for _ in range(4):
            r = self.s.get(config.API_BASE + path, params=params, timeout=30)
            self.requests_made += 1
            if r.status_code == 429:
                time.sleep(61)
                continue
            r.raise_for_status()
            data = r.json()
            errs = data.get("errors")
            if errs:
                if isinstance(errs, dict) and "rateLimit" in errs:
                    time.sleep(61)
                    continue
                if isinstance(errs, dict) and "requests" in errs:
                    raise QuotaExceeded(errs["requests"])
                raise RuntimeError(f"Error de API: {errs}")
            if r.headers.get("X-RateLimit-Remaining") == "0":  # límite por minuto
                time.sleep(61)
            return data.get("response", [])
        raise RuntimeError("Demasiados reintentos")

    def fixtures(self, league, season, date_from, date_to):
        return self.get("/fixtures", league=league, season=season,
                        **{"from": date_from, "to": date_to})

    def fixture_players(self, fixture_id):
        return self.get("/fixtures/players", fixture=fixture_id)

    def leagues(self, league, season):
        return self.get("/leagues", id=league, season=season)
