// Játékvégi elemzés: léptethető tábla, a hibák és a jobb lépések színekkel és nyilakkal jelölve.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Chessground } from 'chessground';
import type { Api } from 'chessground/api';
import type { DrawShape } from 'chessground/draw';
import 'chessground/assets/chessground.base.css';
import 'chessground/assets/chessground.cburnett.css';
import { api } from '../api';
import { useAuth } from '../auth';
import { CLASS_HU, evalHu, isError, localizeText, sanHu } from '../lib';
import { replay, squaresOf, turnOf, uciFromSan } from '../chessutil';
import { StepNav, stepTo, useStepKeys } from '../StepNav';
import type { Step } from '../StepNav';

type Rec = {
  ply: number; move_number: number; color: 'white' | 'black'; played: string; class: string;
  eval_before: string; eval_after: string; loss: number; best: string | null; main_line: string[];
  // Újabb elemzésekben a backend a magyar alakot és a UCI-t is adja; régebbiekben ezeket a kliens számolja.
  uci?: string; played_hu?: string; best_hu?: string | null; best_uci?: string | null; main_line_hu?: string[]; why?: string | null;
};
type Mistake = Rec & { explanation: string };
type Side = { avg_cp_loss: number; counts: Record<string, number>; mistakes: Mistake[] };
type Result = { moves: Rec[]; white: Side; black: Side };

const SIDE_HU = { white: 'Világos', black: 'Sötét' } as const;
// Nyílszín minősítés szerint: a beépített chessground-ecsetek (piros / sárga / zöld).
const BRUSH: Record<string, string> = { blunder: 'red', mistake: 'red', inaccuracy: 'yellow' };

export function Analysis({ gameId }: { gameId: string }) {
  const { me } = useAuth();
  const [data, setData] = useState<any>();
  const [game, setGame] = useState<{ moves: string[]; white_id: number | null; black_id: number | null }>();
  const [error, setError] = useState('');

  useEffect(() => {
    let stop = false;
    const poll = async () => {
      try {
        const r = await api(`/games/${gameId}/analysis`);
        if (stop) return;
        setData(r);
        if (r.status === 'pending' || r.status === 'running') setTimeout(poll, 3000);
      } catch (e: any) { setError(e.message); }
    };
    poll();
    api(`/games/${gameId}`).then((g) => !stop && setGame(g)).catch(() => {});
    return () => { stop = true; };
  }, [gameId]);

  if (error) return <section className="panel wide"><p className="error">{error}</p></section>;
  if (!data || data.status !== 'done') {
    return <section className="panel wide" role="status"><h2>Elemzés</h2><p>{data?.status === 'failed' ? 'Az elemzés nem sikerült.' : 'Az elemzés készül, általában egy percen belül kész…'}</p></section>;
  }
  const orientation = game && game.black_id === me?.id && game.white_id !== me?.id ? 'black' : 'white';
  return <Review result={data.result as Result} movesUci={game?.moves} orientation={orientation} />;
}

function Review({ result, movesUci, orientation }: { result: Result; movesUci?: string[]; orientation: 'white' | 'black' }) {
  const recs = result.moves;
  const boardEl = useRef<HTMLDivElement>(null);
  const cg = useRef<Api>();
  const listRef = useRef<HTMLDivElement>(null);
  const [ply, setPly] = useState(0);
  const [showBest, setShowBest] = useState(false);

  // A játszma lépései: a játszmából, ennek hiányában az elemzés rekordjaiból.
  const uciMoves = useMemo(() => movesUci ?? recs.map((r) => r.uci ?? ''), [movesUci, recs]);
  const hist = useMemo(() => replay(uciMoves), [uciMoves]);
  const total = Math.min(recs.length, hist.sans.length);
  const rec = ply > 0 ? recs[ply - 1] : undefined;
  const explanation = useMemo(() => {
    const byPly = new Map<number, string>();
    for (const side of [result.white, result.black]) for (const m of side.mistakes) byPly.set(m.ply, m.explanation);
    return byPly;
  }, [result]);

  // A jobb lépés: a backend UCI-ja, régebbi elemzésnél a SAN-ból a lépés előtti állásban számolva.
  const bestUci = useCallback((r: Rec): string | undefined => {
    if (r.best_uci) return r.best_uci;
    return r.best ? uciFromSan(hist.fens[r.ply - 1], r.best) : undefined;
  }, [hist]);
  const playedUci = (r: Rec) => r.uci ?? uciMoves[r.ply - 1];
  const hasAlt = !!rec && !!bestUci(rec) && bestUci(rec) !== playedUci(rec);
  const errPlies = useMemo(() => recs.filter((r) => isError(r.class)).map((r) => r.ply), [recs]);

  const go = useCallback((step: Step) => { setShowBest(false); setPly((p) => stepTo(p, total, step)); }, [total]);
  useStepKeys(go);
  const jump = (to: number, best: boolean) => { setPly(to); setShowBest(best); };
  const nextErr = errPlies.find((p) => p > ply);
  const prevErr = [...errPlies].reverse().find((p) => p < ply);

  useEffect(() => {
    if (!boardEl.current) return;
    cg.current = Chessground(boardEl.current, {
      animation: { duration: 150 }, viewOnly: true, coordinates: true,
      highlight: { lastMove: true, check: true }, drawable: { enabled: false, visible: true },
    });
    return () => cg.current?.destroy();
  }, []);

  // Tábla: a lépés utáni állás, vagy „a jobb lépés” nézetben a lépés előtti állás mindkét nyíllal.
  useEffect(() => {
    if (!cg.current) return;
    const best = showBest && hasAlt;
    const pos = best ? ply - 1 : ply;
    const fen = hist.fens[pos] ?? hist.fens[0];
    const shapes: DrawShape[] = [];
    const played = rec ? squaresOf(playedUci(rec)) : undefined;
    const bestSq = rec ? squaresOf(bestUci(rec)) : undefined;
    if (best && rec && played && bestSq) {
      shapes.push({ orig: played[0], dest: played[1], brush: BRUSH[rec.class] ?? 'red' });
      shapes.push({ orig: bestSq[0], dest: bestSq[1], brush: 'green' });
    } else if (rec && isError(rec.class) && played) {
      shapes.push({ orig: played[0], dest: played[1], brush: BRUSH[rec.class] ?? 'red' });
    }
    cg.current.set({
      fen, orientation, turnColor: turnOf(fen), check: hist.checks[pos] ?? false,
      lastMove: squaresOf(pos > 0 ? uciMoves[pos - 1] : undefined),
    });
    cg.current.setAutoShapes(shapes);
  }, [ply, showBest, hist, uciMoves, orientation, rec, hasAlt]);

  useEffect(() => {
    const box = listRef.current;
    const el = box?.querySelector<HTMLElement>('.mv.current');
    if (!box || !el) return;
    if (el.offsetTop < box.scrollTop) box.scrollTop = el.offsetTop;
    else if (el.offsetTop + el.offsetHeight > box.scrollTop + box.clientHeight) box.scrollTop = el.offsetTop + el.offsetHeight - box.clientHeight;
  }, [ply]);

  const cls = rec?.class ?? 'ok';
  const boardClass = `board${rec && isError(cls) && !(showBest && hasAlt) ? ` err-${cls}` : ''}${showBest && hasAlt ? ' view-best' : ''}`;
  const whyText = rec?.why;
  const coachText = rec ? explanation.get(rec.ply) : undefined;
  const lineHu = rec ? (rec.main_line_hu ?? rec.main_line.map(sanHu)) : [];

  return (
    <section className="panel wide analysis">
      <h2>Játékvégi elemzés</h2>
      <div className="summary grid2">
        {(['white', 'black'] as const).map((c) => (
          <p key={c} className="muted">
            <b>{SIDE_HU[c]}</b> · átlagos veszteség: {result[c].avg_cp_loss} cp · pontatlanság: {result[c].counts.inaccuracy} · hiba: {result[c].counts.mistake} · nagy hiba: {result[c].counts.blunder}
          </p>
        ))}
      </div>

      <div className="analysis-grid">
        <div className="boardcol">
          <div className={boardClass}><div ref={boardEl} /></div>
          <StepNav ply={ply} total={total} onStep={go} />
          <div className="row errnav">
            <button type="button" className="ghost" disabled={prevErr === undefined} onClick={() => prevErr !== undefined && jump(prevErr, true)}>← Előző hiba</button>
            <button type="button" className="ghost" disabled={nextErr === undefined} onClick={() => nextErr !== undefined && jump(nextErr, true)}>Következő hiba →</button>
          </div>
          <ul className="legend" aria-label="Jelmagyarázat">
            <li><span className="sw sw-red" /> Hibás lépés (nagy hiba / hiba)</li>
            <li><span className="sw sw-yellow" /> Pontatlanság</li>
            <li><span className="sw sw-green" /> Ide kellett volna lépni</li>
          </ul>
        </div>

        <div className="sidecol">
          <div className={`detail cls-box-${cls}`} aria-live="polite">
            {!rec ? (
              <p className="muted">Kiinduló állás. Lépkedj a nyilakkal, vagy válassz egy lépést a listából.</p>
            ) : (
              <>
                <h3>
                  {rec.move_number}. lépés · {SIDE_HU[rec.color]}: {rec.played_hu ?? sanHu(rec.played)}{' '}
                  <span className={`badge badge-${cls}`}>{CLASS_HU[cls]}</span>
                </h3>
                <p className="muted">Értékelés: {evalHu(rec.eval_before)} → {evalHu(rec.eval_after)}{rec.loss ? ` (−${rec.loss} cp)` : ''}</p>
                {hasAlt && (
                  <>
                    <p>
                      {isError(cls) && <><span className="sw sw-red" /> Játszott: <b>{rec.played_hu ?? sanHu(rec.played)}</b> · </>}
                      <span className="sw sw-green" /> {isError(cls) ? 'Jobb lett volna' : 'A motor ajánlata'}: <b>{rec.best_hu ?? sanHu(rec.best)}</b>
                    </p>
                    <button type="button" className="ghost" onClick={() => setShowBest((v) => !v)}>
                      {showBest ? 'Vissza a játszott lépéshez' : 'Mutasd a jobb lépést a táblán'}
                    </button>
                  </>
                )}
                {isError(cls) && whyText && <p><b>Miért jobb?</b> {localizeText(whyText)}</p>}
                {isError(cls) && coachText && <p className="coach"><b>Edzői magyarázat:</b> {localizeText(coachText)}</p>}
                {hasAlt && lineHu.length > 1 && <p className="muted">A motor főváltozata: {lineHu.join(', ')}</p>}
                {!isError(cls) && !hasAlt && <p className="muted">{cls === 'book' ? 'Elméleti nyitólépés.' : 'Jó lépés, a motor is ezt választaná.'}</p>}
              </>
            )}
          </div>

          <h3>Lépések</h3>
          <div className="movelist" ref={listRef} role="list" aria-label="Lépéslista – kattints egy lépésre">
            {Array.from({ length: Math.ceil(total / 2) }, (_, row) => (
              <div className="mvrow" role="listitem" key={row}>
                <span className="mvnum">{row + 1}.</span>
                {[row * 2, row * 2 + 1].map((i) => i < total ? (
                  <button type="button" key={i} className={`mv cls-mv-${recs[i].class}${ply === i + 1 ? ' current' : ''}`}
                    aria-current={ply === i + 1 ? 'step' : undefined} title={CLASS_HU[recs[i].class]}
                    onClick={() => jump(i + 1, false)}>{recs[i].played_hu ?? sanHu(recs[i].played)}</button>
                ) : <span key={i} />)}
              </div>
            ))}
          </div>
        </div>
      </div>

      <details>
        <summary>Részletes táblázat</summary>
        <div className="scroll">
          <table>
            <thead><tr><th>#</th><th>Szín</th><th>Lépés</th><th>Előtte</th><th>Utána</th><th>Veszteség</th><th>Minősítés</th><th>Legjobb</th></tr></thead>
            <tbody>{recs.map((m) => (
              <tr key={m.ply} className={`cls-${m.class}`}>
                <td>{m.move_number}</td><td>{m.color === 'white' ? 'V' : 'S'}</td><td>{m.played_hu ?? sanHu(m.played)}</td>
                <td>{evalHu(m.eval_before)}</td><td>{evalHu(m.eval_after)}</td><td>{m.loss}</td><td>{CLASS_HU[m.class]}</td><td>{m.best_hu ?? sanHu(m.best)}</td>
              </tr>))}</tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
