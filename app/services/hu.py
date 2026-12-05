"""Magyar bábunevek és lépésjelölések (tiszta függvények, nincs python-chess függőség).

A motor és a védőkorlátok (guards.py) a szabványos angol SAN-jelölést használják (Q, R, B, N, K).
A felhasználónak szánt minden szövegben viszont magyar teljes név szerepel:
Q → Királynő, R → Bástya, B → Futó, N → Huszár, K → Király, a gyalogot nem jelöljük.
A frontend `lib.ts` fájlja ugyanezt a leképezést tartalmazza; a kettőt együtt kell tartani.
"""
import re

# Nagybetűs SAN-jel → magyar név (lépésjelölésekhez).
SAN_PIECE_HU = {"K": "Király", "Q": "Királynő", "R": "Bástya", "B": "Futó", "N": "Huszár"}

# Kisbetűs python-chess jel (chess.piece_symbol) → magyar köznév / tárgyeset (mondatokhoz).
PIECE_HU = {"p": "gyalog", "n": "huszár", "b": "futó", "r": "bástya", "q": "királynő", "k": "király"}
PIECE_ACC = {"p": "gyalogot", "n": "huszárt", "b": "futót", "r": "bástyát", "q": "királynőt", "k": "királyt"}

# Egy SAN-token: sánc, figuralépés, gyalogütés, gyaloglépés (átváltozással), opcionális sakk/matt jellel.
# A guards.SAN_RE-vel egyező szerkezet, csak az átváltozás és a jel külön csoportban van.
SAN_TOKEN = re.compile(
    r"(?<!\w)(O-O-O|O-O|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h]x[a-h][1-8](?:=[QRBN])?|[a-h][1-8](?:=[QRBN])?)([+#]?)(?!\w)"
)


def san_hu(san: str | None) -> str | None:
    """Egyetlen SAN-lépés magyarul: 'Qxf5+' → 'Királynő xf5+', 'O-O' → 'Rövid sánc',
    'e8=Q#' → 'e8=Királynő#', 'Nbd2' → 'Huszár bd2'. A gyaloglépés változatlan."""
    if not san:
        return san
    suffix = ""
    core = san
    if core[-1] in "+#":
        core, suffix = core[:-1], core[-1]
    if core == "O-O":
        return "Rövid sánc" + suffix
    if core == "O-O-O":
        return "Hosszú sánc" + suffix
    if core[0] in SAN_PIECE_HU:
        return f"{SAN_PIECE_HU[core[0]]} {core[1:]}{suffix}"
    if "=" in core:  # átváltozás: e8=Q → e8=Királynő
        head, promo = core.split("=", 1)
        return f"{head}={SAN_PIECE_HU.get(promo, promo)}{suffix}"
    return core + suffix


def localize_text(text: str) -> str:
    """A szövegben talált SAN-lépéseket magyarra cseréli. Idempotens: a már magyar
    jelölés (pl. 'Királynő xf5') nem illeszkedik újra a mintára."""
    return SAN_TOKEN.sub(lambda m: san_hu(m.group(0)) or m.group(0), text)


def san_line_hu(sans: list[str]) -> list[str]:
    return [san_hu(s) or s for s in sans]


# A promptokba kerülő szabály: az LLM ne használjon betűjelet.
NAMING_RULE = (
    "A figurákat mindig magyar teljes nevükön említsd (király, királynő, bástya, futó, huszár, gyalog); "
    "angol betűjelet (K, Q, R, B, N) soha ne használj."
)
