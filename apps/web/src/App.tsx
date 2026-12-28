import { useEffect, useMemo, useState } from "react";
import { ApiError, FightverseApiClient } from "./api/client";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

export function App() {
  const client = useMemo(() => new FightverseApiClient(API_URL), []);
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [user, setUser] = useState<string | null>(null);
  const [leaderboard, setLeaderboard] = useState<Array<Record<string, unknown>>>([]);
  const [error, setError] = useState<string | null>(null);

  async function loadLeaderboard() {
    try {
      setError(null);
      const rows = await client.listLeaderboard(undefined, 20);
      setLeaderboard(rows);
    } catch (e) {
      const err = e as ApiError;
      setError(err.detail ?? "Nie udało się pobrać rankingu.");
    }
  }

  useEffect(() => {
    void loadLeaderboard();
  }, []);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    try {
      setError(null);
      const res = await client.login(identifier, password);
      client.setToken(res.access_token);
      setUser(res.username);
      await loadLeaderboard();
    } catch (e) {
      const err = e as ApiError;
      setError(err.detail ?? "Błąd logowania.");
    }
  }

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 820, margin: "2rem auto" }}>
      <h1>FIGHTVERSE</h1>

      <form onSubmit={handleLogin} style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        <input
          placeholder="Email lub login"
          value={identifier}
          onChange={(e) => setIdentifier(e.target.value)}
        />
        <input
          type="password"
          placeholder="Hasło"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <button type="submit">Zaloguj</button>
        {user && <span>Zalogowano: <strong>{user}</strong></span>}
      </form>

      {error && <p style={{ color: "#b91c1c" }}>{error}</p>}

      <section>
        <h2>Leaderboard</h2>
        <pre>{JSON.stringify(leaderboard, null, 2)}</pre>
      </section>
    </main>
  );
}
