// Sakkállások visszajátszása chess.js-sel (a lépéslista, a léptetés és az elemzőtábla közös alapja).
import { Chess } from 'chess.js';
import type { Key } from 'chessground/types';

export type Replay = {
  fens: string[];     // fens[n] = az állás n lépés után (fens[0] a kiinduló állás)
  sans: string[];     // sans[n] = az (n+1.) fél-lépés szabványos SAN-jelölése
  checks: boolean[];  // checks[n] = az n lépés utáni állásban sakkban áll-e a soron levő fél
};

/** UCI-lépések (e2e4, e7e8q) visszajátszása. Szabálytalan lépésnél megáll, és az addigi állásokat adja. */
export function replay(movesUci: string[]): Replay {
  const chess = new Chess();
  const out: Replay = { fens: [chess.fen()], sans: [], checks: [false] };
  for (const uci of movesUci) {
    try {
      const mv = chess.move({ from: uci.slice(0, 2), to: uci.slice(2, 4), promotion: uci.slice(4, 5) || undefined });
      out.sans.push(mv.san);
      out.fens.push(chess.fen());
      out.checks.push(chess.inCheck());
    } catch {
      break;
    }
  }
  return out;
}

/** Egy UCI-lépés két mezője (a kiemeléshez és a nyilakhoz). */
export const squaresOf = (uci: string | null | undefined): [Key, Key] | undefined =>
  uci && uci.length >= 4 ? [uci.slice(0, 2) as Key, uci.slice(2, 4) as Key] : undefined;

/** SAN → UCI az adott állásban (régebbi elemzéseknél, amelyek még nem tárolták a UCI-t). */
export function uciFromSan(fen: string, san: string): string | undefined {
  try {
    const mv = new Chess(fen).move(san);
    return mv.from + mv.to + (mv.promotion ?? '');
  } catch {
    return undefined;
  }
}

/** A soron levő fél az adott állásban. */
export const turnOf = (fen: string): 'white' | 'black' => (fen.split(' ')[1] === 'b' ? 'black' : 'white');

/** A szabályos lépések: mező → célmezők (a szürke pöttyökhöz). */
export function legalDests(fen: string): Map<Key, Key[]> {
  const dests = new Map<Key, Key[]>();
  for (const m of new Chess(fen).moves({ verbose: true })) {
    const list = dests.get(m.from as Key) ?? [];
    list.push(m.to as Key);
    dests.set(m.from as Key, list);
  }
  return dests;
}
