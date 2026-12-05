import { FormEvent, useState } from 'react';
import { useAuth } from '../auth';

export default function AuthPage() {
  const { login } = useAuth();
  const [register, setRegister] = useState(false);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await login(username, password, register);
    } catch (err: any) {
      setError(err.message);
    }
  };
  return (
    <main className="auth">
      <figure className="auth-art">
        <h1>Sakk</h1>
        <img src="/chess.png" alt="Sakktábla kiinduló állásban" width={392} height={392} />
      </figure>
      <div className="auth-form">
        <p className="muted">Játssz barátokkal vagy a géppel, és kérj edzői tippet a nehéz állásokban.</p>
        <form onSubmit={submit}>
          <label>Felhasználónév
            <input value={username} onChange={(e) => setUsername(e.target.value)} minLength={3} maxLength={24} pattern="[A-Za-z0-9_]+" required autoComplete="username" />
          </label>
          <label>Jelszó
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} required autoComplete={register ? 'new-password' : 'current-password'} />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <button type="submit">{register ? 'Regisztráció' : 'Belépés'}</button>
          <button type="button" className="ghost" onClick={() => setRegister(!register)}>
            {register ? 'Már van fiókom' : 'Új fiókot hozok létre'}
          </button>
        </form>
      </div>
    </main>
  );
}
