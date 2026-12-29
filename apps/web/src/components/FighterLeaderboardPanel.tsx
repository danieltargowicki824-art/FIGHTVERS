import { useEffect, useState } from "react";
import { fetchLeaderboard, type LeaderboardEntry } from "../api/leaderboard";

export function FighterLeaderboardPanel() {
  const [entries, setEntries] = useState<LeaderboardEntry[]>([]);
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
              <th>Rating</th>
              <th>W</th>
              <th>P</th>
            </tr>
          </thead>
          <tbody>
            {entries.length === 0 ? (
              <tr>
                <td colSpan={5}>Brak wpisów w rankingu.</td>
              </tr>
            ) : (
              entries.map((row, idx) => (
                <tr key={`${row.fighter_id}-${idx}`}>
                  <td>{row.rank ?? idx + 1}</td>
                  <td>{row.fighter_name ?? `Zawodnik #${row.fighter_id}`}</td>
                  <td>{row.rating ?? row.elo ?? 1000}</td>
                  <td>{row.wins ?? 0}</td>
                  <td>{row.losses ?? 0}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      )}
    </section>
  );
}
