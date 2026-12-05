import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Chessground } from 'chessground';
import type { Api } from 'chessground/api';
import type { Key } from 'chessground/types';
import { Chess } from 'chess.js';
import 'chessground/assets/chessground.base.css';
import 'chessground/assets/chessground.cburnett.css';
import { api, openSocket } from '../api';
import { useAuth } from '../auth';
import { fmt, localizeText, outcomeLabel, PROMO_CHOICES, sanHu, toUci } from '../lib';
import { legalDests, replay, squaresOf, turnOf } from '../chessutil';
import { StepNav, stepTo, useStepKeys } from '../StepNav';
import type { Step } from '../StepNav';

type Snap = {
  fen: string; moves: string[]; turn: 'white' | 'black'; status: 'active' | 'finished'; result: string | null; reason: string | null;
  white_id: number | null; black_id: number | null; bot_level: string | null; check: boolean; draw_offer_by: string | null;
  clock: { white_ms: number; black_ms: number; running: boolean } | null;
};
type Info = { rated: boolean; bot_level: string | null; hints_used: number };

const REASONS: Record<string, string> = {
  checkmate: 'matt', stalemate: 'patt', resign: 'feladás', agreement: 'döntetlen megegyezéssel', timeout: 'időtúllépés',
  disconnect_timeout: 'a kapcsolat megszakadt', threefold_repetition: 'háromszoros ismétlés', fifty_moves: '50 lépéses szabály',
  insufficient_material: 'elégtelen anyag', fivefold_repetition: 'ötszörös ismétlés', seventyfive_moves: '75 lépéses szabály',
  timeout_vs_insufficient_material: 'időtúllépés, de az ellenfél nem tudna mattot adni',
};

function ClockFace({ ms, running, label, active }: { ms: number; running: boolean; label: string; active: boolean }) {
  const [now, setNow] = useState(Date.now());
  const base = useRef(Date.now());
  useEffect(() => { base.current = Date.now(); setNow(Date.now()); }, [ms]);
  useEffect(() => {
    if (!running) return;
    const t = setInterval(() => setNow(Date.now()), 200);
    return () => clearInterval(t);
  }, [running]);
  const shown = running ? ms - (now - base.current) : ms;
  return <div className={`clock${active ? ' active' : ''}${shown < 10000 && running ? ' low' : ''}`} aria-label={`${label} órája`}>{fmt(shown)}</div>;
}

export default function GameView({ gameId }: { gameId: string }) {
  const { me, reload } = useAuth();
  const boardEl = useRef<HTMLDivElement>(null);
  const cg = useRef<Api>();
  const sock = useRef<ReturnType<typeof openSocket>>();
  const snapRef = useRef<Snap>();
  const [snap, setSnap] = useState<Snap>();
  const [info, setInfo] = useState<Info>();
  const [online, setOnline] = useState(false);
  const [error, setError] = useState('');
  const [hints, setHints] = useState<string[]>([]);
  const [hintsLeft, setHintsLeft] = useState<number | null>(null);
  const [lastHintLevel, setLastHintLevel] = useState(0);
  const [promo, setPromo] = useState<{ from: string; to: string } | null>(null);
  // Partitörténet: null = az élő állás; szám = ennyi lépés utáni korábbi állás (csak nézegetés).
  const [viewPly, setViewPly] = useState<number | null>(null);
  const listRef = useRef<HTMLDivElement>(null);

  const myColor: 'white' | 'black' | undefined = snap ? (snap.white_id === me?.id ? 'white' : snap.black_id === me?.id ? 'black' : undefined) : undefined;

  useEffect(() => {
    api<Info>(`/games/${gameId}`).then(setInfo).catch(() => {});
    sock.current = openSocket(`/ws/game/${gameId}`, (m) => {
      if (m.type === 'state') { snapRef.current = m; setSnap(m); setError(''); if (m.status === 'finished') reload(); }
      if (m.type === 'error') setError(m.message);
    }, setOnline);
    return () => sock.current?.close();
  }, [gameId]);

  // Tábla létrehozása egyszer, frissítése minden állapotüzenetnél. A szerver az igazságforrás.
  useEffect(() => {
    if (!boardEl.current) return;
    cg.current = Chessground(boardEl.current, { animation: { duration: 150 }, highlight: { lastMove: true, check: true } });
    return () => cg.current?.destroy();
  }, []);

  const total = snap?.moves.length ?? 0;
  const movesKey = snap?.moves.join(' ') ?? '';
  const hist = useMemo(() => replay(snap?.moves ?? []), [movesKey]);
  const ply = viewPly === null ? total : Math.min(Math.max(viewPly, 0), total);
  const live = ply >= total;

  const goStep = useCallback((step: Step) => {
    setPromo(null);
    const next = stepTo(ply, total, step);
    setViewPly(next >= total ? null : next); // az utolsó lépésnél újra az élő állást követjük
  }, [ply, total]);
  useStepKeys(goStep, !!snap);

  useEffect(() => {
    if (!snap || !cg.current) return;
    // Élőben a szerver állása az igazság; korábbi állásnál a visszajátszott állás.
    const fen = live ? snap.fen : hist.fens[ply] ?? snap.fen;
    const turn = live ? snap.turn : turnOf(fen);
    const last = squaresOf(ply > 0 ? snap.moves[ply - 1] : undefined);
    const myTurn = live && snap.status === 'active' && myColor === snap.turn;
    if (!live) cg.current.cancelMove(); // kijelölt báb és pöttyök eltüntetése, amíg a múltat nézzük
    cg.current.set({
      fen, orientation: myColor ?? 'white', turnColor: turn, check: live ? snap.check : hist.checks[ply] ?? false,
      lastMove: last,
      movable: {
        free: false, color: myTurn ? myColor : undefined, dests: myTurn ? legalDests(fen) : new Map(), showDests: true,
        events: {
          after: (from, to) => {
            const mv = new Chess(fen).moves({ verbose: true }).find((m) => m.from === from && m.to === to);
            if (mv?.promotion) setPromo({ from, to }); // átváltozásnál a játékos választ bábut
            else sock.current?.send({ type: 'move', uci: toUci(from, to) });
          },
        },
      },
    });
  }, [snap, myColor, viewPly, hist]);

  // A lépéslistában az aktuális lépés mindig látszik.
  useEffect(() => {
    const box = listRef.current;
    const el = box?.querySelector<HTMLElement>('.mv.current');
    if (!box || !el) return;
    if (el.offsetTop < box.scrollTop) box.scrollTop = el.offsetTop;
    else if (el.offsetTop + el.offsetHeight > box.scrollTop + box.clientHeight) box.scrollTop = el.offsetTop + el.offsetHeight - box.clientHeight;
  }, [ply, total]);

  const send = (type: string) => sock.current?.send({ type });
  const canHint = !!info && (!!info.bot_level || !info.rated) && snap?.status === 'active' && myColor === snap.turn;

  const hint = async (level: 1 | 2 | 3) => {
    if (info?.rated && !confirm('Tipp után ez a játszma már nem lesz pontszámos. Folytatod?')) return;
    try {
      const r = await api(`/games/${gameId}/hint`, { body: { level } });
      setHints((h) => [...h, level === 3 ? `Lépés: ${r.move_hu ?? sanHu(r.move)}. ${localizeText(r.text)}` : localizeText(r.text)]);
      setHintsLeft(r.hints_left);
      setLastHintLevel(level);
      if (r.now_unrated) setInfo({ ...info!, rated: false });
    } catch (e: any) {
      setError(e.message);
    }
  };

  const opp = myColor === 'white' ? 'black' : 'white';
  const clockFor = (c: 'white' | 'black') =>
    snap?.clock ? <ClockFace ms={snap.clock[`${c}_ms`]} running={snap.clock.running && snap.turn === c} active={snap.turn === c && snap.status === 'active'} label={c === 'white' ? 'Világos' : 'Sötét'} /> : null;

  return (
    <div className="game">
      <div className="boardcol">
        <div className="side">{clockFor(opp)}<span className="muted">{snap?.bot_level ? `Bot (${snap.bot_level})` : 'Ellenfél'}</span></div>
        <div className="board">
          <div ref={boardEl} />
          {promo && (
            <div className="promo" role="dialog" aria-label="Válaszd ki az új bábut">
              {PROMO_CHOICES.map((c) => (
                <button key={c.key} onClick={() => { sock.current?.send({ type: 'move', uci: toUci(promo.from, promo.to, c.key) }); setPromo(null); }}>{c.label}</button>
              ))}
              <button className="ghost" onClick={() => { setPromo(null); sock.current?.send({ type: 'sync' }); }}>Mégse</button>
            </div>
          )}
        </div>
        <div className="side">{clockFor(myColor ?? 'white')}<span className="muted">Te ({myColor === 'black' ? 'sötét' : 'világos'})</span></div>
        <StepNav ply={ply} total={total} onStep={goStep} />
        {!live && (
          <p className="viewing" role="status">
            Korábbi állást nézel ({ply}/{total}. lépés). <button type="button" className="linkbtn" onClick={() => goStep('end')}>Vissza az aktuális álláshoz</button>
          </p>
        )}
      </div>

      <aside className="panel">
        {!online && <p className="error" role="status">A kapcsolat megszakadt, újracsatlakozás…</p>}
        {snap?.status === 'finished' ? (
          <div role="status">
            <h2>{outcomeLabel(snap.result, myColor)} ({snap.result})</h2>
            <p>{REASONS[snap.reason ?? ''] ?? snap.reason}</p>
            <p className="muted">Az elemzés a háttérben készül, a profilodban találod meg.</p>
            <div className="row"><a className="btn" href={`#/analysis/${gameId}`}>Elemzés</a><a className="btn ghost" href="#/">Új játszma</a></div>
          </div>
        ) : (
          <>
            <h2>{snap ? (snap.turn === myColor ? 'Te jössz' : 'Az ellenfél gondolkodik') : 'Betöltés…'}</h2>
            <div className="row">
              <button className="ghost" onClick={() => confirm('Biztosan feladod?') && send('resign')}>Feladom</button>
              {!snap?.bot_level && snap?.draw_offer_by !== myColor && <button className="ghost" onClick={() => send('offer_draw')}>Döntetlent ajánlok</button>}
            </div>
            {snap?.draw_offer_by && snap.draw_offer_by !== myColor && (
              <div className="row"><span>Az ellenfél döntetlent ajánl.</span>
                <button onClick={() => send('accept_draw')}>Elfogadom</button><button className="ghost" onClick={() => send('decline_draw')}>Elutasítom</button></div>
            )}
            {canHint && (
              <div className="hints">
                <h3>Edző</h3>
                <div className="row">
                  <button className="ghost" onClick={() => hint(1)}>Tipp</button>
                  <button className="ghost" onClick={() => hint(2)}>Pontosabb tipp</button>
                  <button className="ghost" disabled={lastHintLevel < 2} title={lastHintLevel < 2 ? 'Előbb kérj pontosabb tippet' : undefined} onClick={() => hint(3)}>Mutasd a lépést</button>
                </div>
                {hintsLeft !== null && <p className="muted">Még {hintsLeft} tipp maradt.</p>}
              </div>
            )}
          </>
        )}
        {hints.length > 0 && <ul className="hintlog">{hints.map((h, i) => <li key={i}>{h}</li>)}</ul>}
        {error && <p className="error" role="alert">{error}</p>}
        <h3>Lépések</h3>
        <div className="movelist" ref={listRef} role="list" aria-label="Lépéslista – kattints egy lépésre az állás megtekintéséhez">
          {snap && Array.from({ length: Math.ceil(hist.sans.length / 2) }, (_, row) => (
            <div className="mvrow" role="listitem" key={row}>
              <span className="mvnum">{row + 1}.</span>
              {[row * 2, row * 2 + 1].map((i) => hist.sans[i] !== undefined ? (
                <button type="button" key={i} className={`mv${ply === i + 1 ? ' current' : ''}`} aria-current={ply === i + 1 ? 'step' : undefined}
                  onClick={() => { setPromo(null); setViewPly(i + 1 >= total ? null : i + 1); }}>{sanHu(hist.sans[i])}</button>
              ) : <span key={i} />)}
            </div>
          ))}
        </div>
      </aside>
    </div>
  );
}
