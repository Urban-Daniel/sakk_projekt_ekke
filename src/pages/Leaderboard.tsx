import { useEffect, useState } from 'react';
import { api } from '../api';

export default function Leaderboard() {
  const [page, setPage] = useState(1);
  const [data, setData] = useState<any>({ items: [], total: 0, per_page: 20, min_games: 10 });
  useEffect(() => { api(`/leaderboard?page=${page}`).then(setData); }, [page]);
  const pages = Math.max(1, Math.ceil(data.total / data.per_page));
  return (
    <section className="panel wide">
      <h2>Ranglista</h2>
      <p className="muted">Csak a legalább {data.min_games} pontszámos játszmát játszott játékosok szerepelnek.</p>
      {data.items.length === 0 ? <p className="muted">Még senki nem érte el a ranglistához szükséges játszmaszámot.</p> : (
        <table>
          <thead><tr><th>#</th><th>Játékos</th><th>Elo</th><th>Játszmák</th></tr></thead>
          <tbody>{data.items.map((u: any) => <tr key={u.username}><td>{u.rank}</td><td>{u.username}</td><td>{u.elo}</td><td>{u.rated_games}</td></tr>)}</tbody>
        </table>
      )}
      <div className="row">
        <button className="ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>Előző</button>
        <span className="muted">{page} / {pages}</span>
        <button className="ghost" disabled={page >= pages} onClick={() => setPage(page + 1)}>Következő</button>
      </div>
    </section>
  );
}
