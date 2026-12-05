import { createContext, useContext, useEffect, useRef, useState, ReactNode } from 'react';
import { api, openSocket } from './api';
import { useAuth } from './auth';
import { timeControlLabel } from './lib';

export type Invite = { invite_id: string; from: string; base_seconds: number; inc_seconds: number; rated: boolean };
type Ctx = { lastEvent: any; invite: Invite | null; dismissInvite: () => void; goToGame: (id: string) => void };

const PresenceCtx = createContext<Ctx>(null as any);
export const usePresence = () => useContext(PresenceCtx);

// Egyetlen jelenlét-kapcsolat az egész alkalmazásnak: barátlista-frissítés, meghívók, játékindulás.
export function PresenceProvider({ children }: { children: ReactNode }) {
  const { me } = useAuth();
  const [lastEvent, setLastEvent] = useState<any>(null);
  const [invite, setInvite] = useState<Invite | null>(null);
  const timer = useRef<number>();

  const goToGame = (id: string) => (location.hash = `#/game/${id}`);

  useEffect(() => {
    if (!me) return;
    const sock = openSocket('/ws/presence', (m) => {
      setLastEvent({ ...m, at: Date.now() });
      if (m.type === 'invite') {
        setInvite(m);
        window.clearTimeout(timer.current);
        timer.current = window.setTimeout(() => setInvite(null), m.expires_in * 1000);
      }
      if (m.type === 'game_started') goToGame(m.game_id);
    });
    return () => sock.close();
  }, [me?.id]);

  return (
    <PresenceCtx.Provider value={{ lastEvent, invite, dismissInvite: () => setInvite(null), goToGame }}>
      {children}
      {invite && <InviteToast invite={invite} onDone={() => setInvite(null)} goToGame={goToGame} />}
    </PresenceCtx.Provider>
  );
}

function InviteToast({ invite, onDone, goToGame }: { invite: Invite; onDone: () => void; goToGame: (id: string) => void }) {
  const respond = async (accept: boolean) => {
    try {
      const r = await api(`/friends/invites/${invite.invite_id}/respond`, { body: { accept } });
      onDone();
      if (r.accepted) goToGame(r.game_id);
    } catch (e: any) {
      alert(e.message);
      onDone();
    }
  };
  return (
    <div className="toast" role="alert">
      <strong>{invite.from}</strong> játszmára hív
      <span className="muted">
        {' '}
        ({timeControlLabel(invite.base_seconds, invite.inc_seconds)}, {invite.rated ? 'pontszámos' : 'barátságos'})
      </span>
      <div className="row">
        <button onClick={() => respond(true)}>Elfogadom</button>
        <button className="ghost" onClick={() => respond(false)}>Elutasítom</button>
      </div>
    </div>
  );
}
