// Vékony API-kliens: automatikus tokenfrissítés 401 esetén.
// Megjegyzés: a tokenek localStorage-ban vannak (egyszerű, de XSS esetén kiolvasható);
// éles üzemben érdemes httpOnly cookie-ra váltani.
type Tokens = { access_token: string; refresh_token: string };

let tokens: Tokens | null = JSON.parse(localStorage.getItem('tokens') || 'null');

export function setTokens(t: Tokens | null) {
  tokens = t;
  if (t) localStorage.setItem('tokens', JSON.stringify(t));
  else localStorage.removeItem('tokens');
}
export const hasTokens = () => tokens !== null;
export const accessToken = () => tokens?.access_token ?? '';

async function refresh(): Promise<boolean> {
  if (!tokens) return false;
  const res = await fetch('/api/auth/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: tokens.refresh_token }),
  });
  if (!res.ok) {
    setTokens(null);
    return false;
  }
  setTokens(await res.json());
  return true;
}

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown } = {}): Promise<T> {
  const run = () =>
    fetch('/api' + path, {
      method: opts.method ?? (opts.body ? 'POST' : 'GET'),
      headers: {
        'Content-Type': 'application/json',
        ...(tokens ? { Authorization: `Bearer ${tokens.access_token}` } : {}),
      },
      body: opts.body ? JSON.stringify(opts.body) : undefined,
    });
  let res = await run();
  if (res.status === 401 && path !== '/auth/login' && (await refresh())) res = await run();
  if (res.status === 401 && path !== '/auth/login') {
    setTokens(null);
    window.dispatchEvent(new Event('logged-out'));
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(typeof err.detail === 'string' ? err.detail : 'Hiba történt.');
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

// Újracsatlakozó WebSocket: az első üzenetben hitelesít, szakadás után újrapróbálkozik.
export function openSocket(path: string, onMessage: (m: any) => void, onStatus?: (open: boolean) => void) {
  let ws: WebSocket | null = null;
  let closed = false;
  let delay = 500;
  let ping: number | undefined;

  const connect = () => {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    ws = new WebSocket(`${proto}://${location.host}${path}`);
    ws.onopen = () => {
      delay = 500;
      ws!.send(JSON.stringify({ type: 'auth', token: accessToken() }));
      onStatus?.(true);
      ping = window.setInterval(() => ws?.readyState === 1 && ws.send('{"type":"ping"}'), 15000);
    };
    ws.onmessage = (e) => onMessage(JSON.parse(e.data));
    ws.onclose = (e) => {
      window.clearInterval(ping);
      onStatus?.(false);
      if (closed || e.code === 4404) return;
      if (e.code === 4401) refresh();
      setTimeout(connect, delay);
      delay = Math.min(delay * 2, 5000);
    };
  };
  connect();
  return {
    send: (m: unknown) => ws?.readyState === 1 && ws.send(JSON.stringify(m)),
    close: () => {
      closed = true;
      window.clearInterval(ping);
      ws?.close();
    },
  };
}
