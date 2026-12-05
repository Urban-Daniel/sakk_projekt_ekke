import { useEffect, useState } from 'react';
import { AuthProvider, useAuth } from './auth';
import { PresenceProvider } from './presence';
import AuthPage from './pages/AuthPage';
import Lobby from './pages/Lobby';
import GameView from './pages/GameView';
import Friends from './pages/Friends';
import Leaderboard from './pages/Leaderboard';
import Profile from './pages/Profile';
import { Analysis } from './pages/Analysis';

function useRoute() {
  const [hash, setHash] = useState(location.hash || '#/');
  useEffect(() => {
    const on = () => setHash(location.hash || '#/');
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);
  return hash.replace(/^#\/?/, '').split('/');
}

function Shell() {
  const { me, ready, logout } = useAuth();
  const [page, arg] = useRoute();
  if (!ready) return null;
  if (!me) return <AuthPage />;

  const link = (to: string, label: string) => (
    <a href={`#/${to}`} aria-current={page === to ? 'page' : undefined}>{label}</a>
  );
  return (
    <PresenceProvider>
      <header className="top">
        <a className="brand" href="#/">Sakk</a>
        <nav>
          {link('', 'Játék')}
          {link('friends', 'Barátok')}
          {link('leaderboard', 'Ranglista')}
          {link('profile', 'Profil')}
        </nav>
        <span className="who">{me.username} · {me.elo}</span>
        <button className="ghost" onClick={logout}>Kilépés</button>
      </header>
      <main>
        {page === 'game' && <GameView key={arg} gameId={arg} />}
        {page === 'friends' && <Friends />}
        {page === 'leaderboard' && <Leaderboard />}
        {page === 'profile' && <Profile />}
        {page === 'analysis' && <Analysis gameId={arg} />}
        {(page === '' || page === 'join') && <Lobby joinToken={page === 'join' ? arg : undefined} />}
      </main>
    </PresenceProvider>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Shell />
    </AuthProvider>
  );
}
