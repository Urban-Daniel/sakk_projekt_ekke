import { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { api, hasTokens, setTokens } from './api';

export type Me = { id: number; username: string; elo: number; rated_games: number; wins: number; losses: number; draws: number };
type Ctx = { me: Me | null; ready: boolean; login: (u: string, p: string, register: boolean) => Promise<void>; logout: () => void; reload: () => Promise<void> };

const AuthCtx = createContext<Ctx>(null as any);
export const useAuth = () => useContext(AuthCtx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [ready, setReady] = useState(false);

  const reload = async () => {
    try {
      setMe(hasTokens() ? await api<Me>('/users/me') : null);
    } catch {
      setMe(null);
    }
    setReady(true);
  };
  useEffect(() => {
    reload();
    const off = () => setMe(null);
    window.addEventListener('logged-out', off);
    return () => window.removeEventListener('logged-out', off);
  }, []);

  const login = async (username: string, password: string, register: boolean) => {
    setTokens(await api(register ? '/auth/register' : '/auth/login', { body: { username, password } }));
    await reload();
  };
  const logout = () => {
    setTokens(null);
    setMe(null);
  };
  return <AuthCtx.Provider value={{ me, ready, login, logout, reload }}>{children}</AuthCtx.Provider>;
}
