"""Elo-számítás (tiszta függvények, külső függőség nélkül).

Tervezési döntések:
- K-faktor: az első 30 pontszámos játszmában 40, utána 20, 2400 felett 10.
- Két ember között a két játékos K-faktorának ÁTLAGÁT használjuk, így a pontváltozás
  pontosan zéróösszegű (eltérő K-nál a két változás nem lenne egymás ellentettje).
- Bot ellen csak az ember pontja változik; a nyereség felső korláttal rendelkezik,
  és a sokkal gyengébb botok ellen nem jár pont.
"""

START_ELO = 1200
PROVISIONAL_GAMES = 30
BOT_MAX_GAIN = 12          # egy bot elleni győzelemmel szerezhető maximum
BOT_NO_GAIN_MARGIN = 200   # ennyivel gyengébb bot ellen nem jár pont


def expected_score(rating: float, opponent: float) -> float:
    return 1.0 / (1.0 + 10 ** ((opponent - rating) / 400.0))


def k_factor(rated_games: int, rating: float) -> int:
    if rated_games < PROVISIONAL_GAMES:
        return 40
    if rating >= 2400:
        return 10
    return 20


def pair_deltas(ra: int, games_a: int, rb: int, games_b: int, score_a: float) -> tuple[int, int]:
    """Visszaadja (A változása, B változása) értékét; az összegük mindig 0."""
    k = (k_factor(games_a, ra) + k_factor(games_b, rb)) / 2
    delta_a = round(k * (score_a - expected_score(ra, rb)))
    return delta_a, -delta_a


def bot_delta(rating: int, rated_games: int, bot_elo: int, score: float) -> int:
    """Az ember pontváltozása bot ellen (a bot pontja nem változik)."""
    delta = round(k_factor(rated_games, rating) * (score - expected_score(rating, bot_elo)))
    if delta > 0:
        if rating >= bot_elo + BOT_NO_GAIN_MARGIN:
            return 0
        return min(delta, BOT_MAX_GAIN)
    return delta
