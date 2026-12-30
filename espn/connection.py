import requests
from config import LEAGUE_ID, SEASON, ESPN_S2, SWID

class ESPNConnection:

    def __init__(self):
        self.session = requests.Session()

        self.session.headers.update({
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json, text/plain, */*",
            "Origin": "https://fantasy.espn.com",
            "Referer": "https://fantasy.espn.com/"
        })

        if ESPN_S2 and SWID:
            self.session.cookies.update({
                "espn_s2": ESPN_S2,
                "SWID": SWID
            })

    def get_league(self):

        if not LEAGUE_ID:
            raise ValueError("League ID não configurado.")

        url = (
            "https://lm-api-reads.fantasy.espn.com/apis/v3/"
            f"games/fba/seasons/{SEASON}/segments/0/"
            f"leagues/{LEAGUE_ID}"
        )

        params = [
            ("view", "mTeam"),
            ("view", "mRoster"),
            ("view", "mSettings")
        ]

        response = self.session.get(
            url,
            params=params,
            timeout=30
        )

        print(f"HTTP Status: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type')}")

        if not response.ok:
            print("Resposta inicial:", response.text[:500])
            response.raise_for_status()

        try:
            return response.json()

        except requests.exceptions.JSONDecodeError:
            print("\nA ESPN não retornou JSON válido.")
            print("Conteúdo recebido:")
            print(response.text[:800])
            raise RuntimeError(
                "Resposta incompatível com JSON. "
                "Verifique o diagnóstico acima."
            )
