import { useEffect, useState } from 'react';
import { api } from '../api';

type Level = { key: string; name: string; nominal_elo: number; rated: boolean };
type Open = { id: string; creator: string; creator_elo: number; creator_color: string; base_seconds: number; inc_seconds: number; rated: boolean };

const go = (id: string) => (location.hash = `#/game/${id}`);

export default function Lobby({ joinToken }: { joinToken?: string }) {
  const [levels, setLevels] = useState<Level[]>([]);
  const [open, setOpen] = useState<Open[]>([]);
  const [level, setLevel] = useState('beginner');
  const [minutes, setMinutes] = useState(5);
  const [inc, setInc] = useState(3);
  const [rated, setRated] = useState(false);
  const [color, setColor] = useState('random');
  const [link, setLink] = useState('');
  const [error, setError] = useState('');

  const loadOpen = () => api<Open[]>('/games/open').then(setOpen).catch(() => {});
  useEffect(() => {
    api<Level[]>('/games/bot-levels').then(setLevels);
    loadOpen();
    const t = setInterval(loadOpen, 5000);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    if (joinToken) api('/games/join', { body: { token: joinToken } }).then((g: any) => go(g.id)).catch((e) => setError(e.message));
  }, [joinToken]);

  const create = async (mode: 'open' | 'link' | 'bot') => {
    setError('');
    try {
      const g = await api('/games', {
        body: { mode, color, base_seconds: mode === 'bot' ? 0 : minutes * 60, inc_seconds: inc, rated, bot_level: mode === 'bot' ? level : undefined },
      });
      if (mode === 'bot') go(g.id);
      else if (mode === 'link') setLink(`${location.origin}/#/join/${g.invite_token}`);
      else setError('Nyitott kihívás létrehozva, várakozás ellenfélre… (a játszma automatikusan elindul)');
    } catch (e: any) {
      setError(e.message);
    }
  };
  const botRated = levels.find((l) => l.key === level)?.rated;

  return (
    <div className="grid2">
      <section className="panel">
        <h2>Új játszma</h2>
        <label>Szín
          <select value={color} onChange={(e) => setColor(e.target.value)}>
            <option value="random">Véletlen</option><option value="white">Világos</option><option value="black">Sötét</option>
          </select>
        </label>
        <label className="check">
          <input type="checkbox" checked={rated} onChange={(e) => setRated(e.target.checked)} /> Pontszámos játszma
        </label>

        <h3>Gép ellen</h3>
        <label>Nehézség
          <select value={level} onChange={(e) => setLevel(e.target.value)}>
            {levels.map((l) => <option key={l.key} value={l.key}>{l.name} (~{l.nominal_elo}){l.rated ? '' : ' – nem pontszámos'}</option>)}
          </select>
        </label>
        <button onClick={() => create('bot')} disabled={rated && !botRated}>Játék a géppel</button>
        {rated && !botRated && <p className="muted">Ez a szint nem ad pontot; kapcsold ki a pontszámos módot.</p>}

        <h3>Emberi ellenfél ellen</h3>
        <div className="row">
          <label>Alapidő (perc)<input type="number" min={1} max={120} value={minutes} onChange={(e) => setMinutes(+e.target.value)} /></label>
          <label>Növekmény (mp)<input type="number" min={0} max={60} value={inc} onChange={(e) => setInc(+e.target.value)} /></label>
        </div>
        <div className="row">
          <button onClick={() => create('open')}>Nyitott kihívás</button>
          <button className="ghost" onClick={() => create('link')}>Meghívó link</button>
        </div>
        {link && <p>Küldd el ezt a linket: <input readOnly value={link} onFocus={(e) => e.target.select()} /></p>}
        {error && <p className="muted" role="status">{error}</p>}
      </section>

      <section className="panel">
        <h2>Nyitott kihívások</h2>
        {open.length === 0 && <p className="muted">Most nincs nyitott kihívás. Hozz létre egyet, vagy hívj meg egy barátot.</p>}
        <ul className="list">
          {open.map((g) => (
            <li key={g.id}>
              <span><strong>{g.creator}</strong> ({g.creator_elo}) · {g.base_seconds / 60}+{g.inc_seconds} · {g.rated ? 'pontszámos' : 'barátságos'}</span>
              <button onClick={() => api(`/games/${g.id}/join`, { method: 'POST' }).then(() => go(g.id)).catch((e) => setError(e.message))}>Csatlakozom</button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
