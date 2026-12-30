from espn_api.basketball import League

from config import (
    LEAGUE_ID,
    SEASON,
    ESPN_S2,
    SWID,
)


class ESPNConnection:

    def __init__(self):
        self.league_id = LEAGUE_ID
        self.season = SEASON
        self.espn_s2 = ESPN_S2
        self.swid = SWID

    def get_league_client(self):
        if not self.espn_s2 or not self.swid:
            raise ValueError(
                "Credenciais ESPN nao configuradas."
            )

        return League(
            league_id=self.league_id,
            year=self.season,
            espn_s2=self.espn_s2,
            swid=self.swid,
        )

    def get_league(self):
        return self.get_league_client()
