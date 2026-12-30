from espn.connection import ESPNConnection
from analysis.export import export_league
from config import LEAGUE_ID, SEASON

def main():
    print("=" * 50)
    print("       NBA FANTASY ANALYZER")
    print("=" * 50)

    print(f"\nLiga: {LEAGUE_ID}")
    print(f"Temporada: {SEASON}")
    print("\nBuscando dados na ESPN...")

    try:
        api = ESPNConnection()
        league = api.get_league()

        print("\nConexao com ESPN confirmada!")

        settings = league.get("settings", {})
        print(f"Nome da liga: {settings.get('name', 'Nao informado')}")

        export_league(league)

        print("\nColeta finalizada!")

    except Exception as error:
        print(f"\nERRO NA COLETA: {error}")
        raise

if __name__ == "__main__":
    main()
