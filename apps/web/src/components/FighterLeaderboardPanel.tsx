import { useEffect, useState } from "react";
import { fetchLeaderboard, type FighterLeaderboardEntry } from "../api/leaderboard";

export function FighterLeaderboardPanel() {
  const [entries, setEntries] = useState<FighterLeaderboardEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const rows = await fetchLeaderboard();
      setEntries(rows);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Nieznany błąd";
      setError(`Błąd rankingu (${msg})`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <section className="leaderboard-panel" aria-label="Ranking zawodników">
      <h3>Ranking zawodników</h3>
      <button type="button" onClick={() => void load()} disabled={loading}>
        Odśwież
      </button>

      {loading && <p role="status">Ładowanie rankingu...</p>}
      {error && <p role="alert">{error}</p>}

      {!loading && !error && (
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Zawodnik</th>
              <th>Kategoria</th>
              <th>W</th>
              <th>R</th>
              <th>P</th>
            </tr>
          </thead>
          <tbody>
            {entries.length === 0 ? (
              <tr>
                <td colSpan={6}>Brak wpisów w rankingu.</td>
              </tr>
            ) : (
              entries.map((row, idx) => (
                <tr key={row.id}>
                  <td>{idx + 1}</td>
                  <td>{row.ring_name}</td>
                  <td>{row.weight_class}</td>
                  <td>{row.wins}</td>
                  <td>{row.draws}</td>
                  <td>{row.losses}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      )}
    </section>
  );
}
