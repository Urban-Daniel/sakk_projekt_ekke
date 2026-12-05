// Tiszta segédfüggvények (külön fájlban, hogy egyszerűen tesztelhetők legyenek).

/** Hátralévő idő mm:ss alakban; a negatív érték 0:00. */
export const fmt = (ms: number): string => {
  const s = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
};

/** UCI-lépés összeállítása; átváltozásnál a bábu betűje (q, r, b, n) kerül a végére. */
export const toUci = (from: string, to: string, promotion?: string): string => from + to + (promotion ?? '');

export const PROMO_CHOICES = [
  { key: 'q', label: 'Királynő' },
  { key: 'r', label: 'Bástya' },
  { key: 'b', label: 'Futó' },
  { key: 'n', label: 'Huszár' },
] as const;

/** A kiválasztott meghívási időkontroll szövege. */
export const timeControlLabel = (baseSeconds: number, incSeconds: number): string =>
  baseSeconds ? `${baseSeconds / 60}+${incSeconds}` : 'óra nélkül';

/** Az eredmény felhasználóbarát szövege a játékos szemszögéből. */
export function outcomeLabel(result: string | null, myColor?: 'white' | 'black'): string {
  if (!result) return '';
  if (result === '1/2-1/2') return 'Döntetlen';
  if (!myColor) return result;
  const whiteWon = result === '1-0';
  return whiteWon === (myColor === 'white') ? 'Nyertél' : 'Vesztettél';
}

// ---- Magyar bábunevek ------------------------------------------------------------------------
// A backend `services/hu.py` fájljával megegyező leképezés; a kettőt együtt kell tartani.

export const SAN_PIECE_HU: Record<string, string> = { K: 'Király', Q: 'Királynő', R: 'Bástya', B: 'Futó', N: 'Huszár' };

// Lookbehind helyett az előtte álló nem-szó karaktert fogjuk meg (a Safari 16.4 előtti verziói nem ismerik a lookbehindet).
const SAN_TOKEN = /(^|\W)(O-O-O|O-O|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h]x[a-h][1-8](?:=[QRBN])?|[a-h][1-8](?:=[QRBN])?)([+#]?)(?!\w)/g;

/** Egyetlen SAN-lépés magyarul: Qxf5+ → „Királynő xf5+”, O-O → „Rövid sánc”, e8=Q# → „e8=Királynő#”. */
export function sanHu(san: string | null | undefined): string {
  if (!san) return '';
  let core = san;
  let suffix = '';
  if (/[+#]$/.test(core)) { suffix = core.slice(-1); core = core.slice(0, -1); }
  if (core === 'O-O') return 'Rövid sánc' + suffix;
  if (core === 'O-O-O') return 'Hosszú sánc' + suffix;
  if (SAN_PIECE_HU[core[0]]) return `${SAN_PIECE_HU[core[0]]} ${core.slice(1)}${suffix}`;
  if (core.includes('=')) {
    const [head, promo] = core.split('=');
    return `${head}=${SAN_PIECE_HU[promo] ?? promo}${suffix}`;
  }
  return core + suffix;
}

/** A szövegben talált SAN-lépések magyarra cserélése (idempotens). */
export const localizeText = (text: string): string =>
  text.replace(SAN_TOKEN, (_m, pre: string, tok: string, suffix: string) => pre + sanHu(tok + suffix));

/** Kiértékelés magyar felirata: „+0.35” marad, „M3” → „matt 3 lépésben”, „-M2” → „matt ellened 2 lépésben”. */
export function evalHu(label: string): string {
  const m = /^(-?)M(\d+)$/.exec(label);
  if (!m) return label;
  return m[1] ? `matt ellened ${m[2]} lépésben` : `matt ${m[2]} lépésben`;
}

/** Lépésminősítések magyar nevei (az elemzés és a lépéslista közös szótára). */
export const CLASS_HU: Record<string, string> = { ok: 'jó', inaccuracy: 'pontatlanság', mistake: 'hiba', blunder: 'nagy hiba', book: 'nyitás' };
export const isError = (cls: string): boolean => cls === 'inaccuracy' || cls === 'mistake' || cls === 'blunder';
