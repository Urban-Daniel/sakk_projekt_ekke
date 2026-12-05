import { useEffect, useState } from 'react';
import { api } from '../api';
import { useAuth } from '../auth';

type G = { id: string; color: string; opponent: string; rated: boolean; result: string; outcome: 'win' | 'loss' | 'draw'; reason: string; elo_delta: number | null; finished_at: string; analysis: string | null };
const OUT = { win: 'győzelem', loss: 'vereség', draw: 'döntetlen' };

export default function Profile() {
  const { me, reload } = useAuth();
  const [games, setGames] = useState<G[]>([]);
  useEffect(() => { reload(); api<G[]>('/users/me/games').then(setGames); }, []);
  if (!me) return null;
  return (
    <section className="panel wide">
      <h2>{me.username}</h2>
      <div className="stats">
        <div><b>{me.elo}</b><span>Elo</span></div>
        <div><b>{me.wins}</b><span>győzelem</span></div>
        <div><b>{me.losses}</b><span>vereség</span></div>
        <div><b>{me.draws}</b><span>döntetlen</span></div>
      </div>
      <h3>Játszmák</h3>
      {games.length === 0 ? <p className="muted">Még nincs lejátszott játszmád.</p> : (
        <table>
          <thead><tr><th>Ellenfél</th><th>Szín</th><th>Eredmény</th><th>Elo</th><th>Dátum</th><th /></tr></thead>
          <tbody>{games.map((g) => (
            <tr key={g.id}>
              <td>{g.opponent}{g.rated ? '' : ' (barátságos)'}</td><td>{g.color === 'white' ? 'világos' : 'sötét'}</td>
              <td>{OUT[g.outcome]}</td><td>{g.elo_delta === null ? '–' : (g.elo_delta > 0 ? '+' : '') + g.elo_delta}</td>
              <td>{new Date(g.finished_at).toLocaleDateString('hu-HU')}</td>
              <td>{g.analysis ? <a href={`#/analysis/${g.id}`}>{g.analysis === 'done' ? 'Elemzés' : 'Készül…'}</a> : '–'}</td>
            </tr>))}</tbody>
        </table>
      )}
    </section>
  );
}
