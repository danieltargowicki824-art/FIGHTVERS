import { useState, type FormEvent } from "react";
import { getAuthToken, login, setAuthToken } from "../api/auth";

export interface AuthSessionUser {
  username?: string;
  account_id?: number;
}

interface AuthSessionBarProps {
  onSessionChange?: (user: AuthSessionUser | null) => void;
}

export function AuthSessionBar({ onSessionChange }: AuthSessionBarProps) {
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState<string | null>(null);
  const [hasToken, setHasToken] = useState<boolean>(() => Boolean(getAuthToken()));
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await login(identifier.trim(), password);
      const accountId = (res as { account_id?: number }).account_id;
      setUsername(res.username);
      setHasToken(true);
      setPassword("");
      onSessionChange?.({ username: res.username, account_id: accountId });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Nieznany błąd";
      setError(`Błąd logowania (${msg})`);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    setAuthToken(null);
    setUsername(null);
    setHasToken(false);
    setError(null);
    onSessionChange?.(null);
  };

  if (hasToken) {
    return (
      <div className="auth-bar" role="status">
        <span>Zalogowano{username ? `: ${username}` : " (token aktywny)"}</span>
        <button type="button" onClick={handleLogout}>
          Wyloguj
        </button>
      </div>
    );
  }

  return (
    <form className="auth-bar" onSubmit={(e) => void handleLogin(e)}>
      <input
        type="text"
        placeholder="Login / e-mail"
        value={identifier}
        onChange={(e) => setIdentifier(e.target.value)}
        required
      />
      <input
        type="password"
        placeholder="Hasło"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        required
      />
      <button type="submit" disabled={loading}>
        Zaloguj
      </button>
      {error && <span role="alert">{error}</span>}
    </form>
  );
}