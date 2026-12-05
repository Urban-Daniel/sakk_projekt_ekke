import { FormEvent, useCallback, useEffect, useState } from 'react';
import { api } from '../api';
import { usePresence } from '../presence';
import { timeControlLabel } from '../lib';

const CONTROLS = [[180, 2], [300, 3], [600, 0], [900, 10]] as const;

type Friend = { id: number; username: string; elo: number; status: 'online' | 'offline' | 'in_game' };
type Req = { id: number; username: string };
const LABEL = { online: 'online', offline: 'offline', in_game: 'játékban' } as const;

export default function Friends() {
  const { lastEvent } = usePresence();
  const [data, setData] = useState<{ friends: Friend[]; incoming: Req[]; outgoing: Req[] }>({ friends: [], incoming: [], outgoing: [] });
  const [name, setName] = useState('');
  const [msg, setMsg] = useState('');
  const [tc, setTc] = useState(1);
  const [rated, setRated] = useState(false);

  const load = useCallback(() => api('/friends').then(setData), []);
  useEffect(() => { load(); }, [load]);

  // Valós idejű frissítés: a jelenlét-események a listát azonnal módosítják.
  useEffect(() => {
    if (!lastEvent) return;
    if (lastEvent.type === 'presence') {
      setData((d) => ({ ...d, friends: d.friends.map((f) => (f.id === lastEvent.user_id ? { ...f, status: lastEvent.status } : f)) }));
    } else if (lastEvent.type === 'friend_request' || lastEvent.type === 'friend_update') load();
    else if (lastEvent.type === 'invite_declined') setMsg(`${lastEvent.by} elutasította a meghívást.`);
  }, [lastEvent, load]);

  const act = (p: Promise<any>, ok = '') => p.then(() => { setMsg(ok); load(); }).catch((e) => setMsg(e.message));
  const add = (e: FormEvent) => { e.preventDefault(); act(api('/friends/requests', { body: { username: name } }), 'Kérelem elküldve.'); setName(''); };
  const invite = (f: Friend) => act(api('/friends/invites', { body: { username: f.username, base_seconds: CONTROLS[tc][0], inc_seconds: CONTROLS[tc][1], rated } }), `Meghívó elküldve ${f.username} részére (lejár 60 mp múlva).`);

  return (
    <div className="grid2">
      <section className="panel">
        <h2>Barátok</h2>
        <div className="row">
          <label>Időkontroll
            <select value={tc} onChange={(e) => setTc(+e.target.value)}>
              {CONTROLS.map(([b, i], k) => <option key={k} value={k}>{timeControlLabel(b, i)}</option>)}
            </select>
          </label>
          <label className="check"><input type="checkbox" checked={rated} onChange={(e) => setRated(e.target.checked)} /> Pontszámos</label>
        </div>
        {data.friends.length === 0 && <p className="muted">Még nincs barátod. Add meg egy felhasználónevet a jelöléshez.</p>}
        <ul className="list">
          {data.friends.map((f) => (
            <li key={f.id}>
              <span><i className={`dot ${f.status}`} aria-hidden /> <strong>{f.username}</strong> ({f.elo}) <span className="muted">{LABEL[f.status]}</span></span>
              <span className="row">
                <button disabled={f.status !== 'online'} title={f.status === 'in_game' ? 'Éppen játszik' : undefined} onClick={() => invite(f)}>Játékra hívom</button>
                <button className="ghost" onClick={() => confirm(`Blokkolod: ${f.username}?`) && act(api('/friends/block', { body: { username: f.username } }), 'Blokkolva.')}>Blokkolás</button>
              </span>
            </li>
          ))}
        </ul>
        {msg && <p className="muted" role="status">{msg}</p>}
      </section>

      <section className="panel">
        <h2>Kérelmek</h2>
        <form className="row" onSubmit={add}>
          <input placeholder="Felhasználónév" value={name} onChange={(e) => setName(e.target.value)} required />
          <button type="submit">Jelölés</button>
        </form>
        <h3>Beérkezett</h3>
        <ul className="list">
          {data.incoming.map((r) => (
            <li key={r.id}><strong>{r.username}</strong>
              <span className="row">
                <button onClick={() => act(api(`/friends/requests/${r.id}/respond`, { body: { accept: true } }))}>Elfogadom</button>
                <button className="ghost" onClick={() => act(api(`/friends/requests/${r.id}/respond`, { body: { accept: false } }))}>Elutasítom</button>
              </span></li>
          ))}
          {data.incoming.length === 0 && <li className="muted">Nincs beérkezett kérelem.</li>}
        </ul>
        <h3>Elküldött</h3>
        <ul className="list">
          {data.outgoing.map((r) => (
            <li key={r.id}><strong>{r.username}</strong>
              <button className="ghost" onClick={() => act(api(`/friends/requests/${r.id}`, { method: 'DELETE' }))}>Visszavonom</button></li>
          ))}
          {data.outgoing.length === 0 && <li className="muted">Nincs függő kérelem.</li>}
        </ul>
      </section>
    </div>
  );
}
