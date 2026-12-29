import { useEffect, useState } from "react";
import {
  fetchSeasonStandings,
  fetchSeasons,
  type Season,
  type SeasonStandingRow,
} from "../api/seasons";

export function SeasonsStandingsPanel() {
  const [seasons, setSeasons] = useState<Season[]>([]);
  const [selectedSeasonId, setSelectedSeasonId] = useState<number>(1);
  const [standings, setStandings] = useState<SeasonStandingRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadStandings = async (seasonId: number) => {
    setLoading(true);
    setError(null);
    try {
      const rows = await fetchSeasonStandings(seasonId);
      setStandings(rows);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Nieznany błąd";
      setError(`Błąd tabeli ligowej (${msg})`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;
    fetchSeasons()
      .then((list) => {
        if (!active) return;
        setSeasons(list);
        if (list.length > 0) {
          const firstId = list[0].id;
          setSelectedSeasonId(firstId);
          void loadStandings(firstId);
        } else {
          void loadStandings(1);
        }
      })
      .catch(() => {
        if (!active) return;
        void loadStandings(1);
      });

    return () => {
      active = false;
    };
  }, []);

  const handleSeasonChange = (seasonId: number) => {
    setSelectedSeasonId(seasonId);
    void loadStandings(seasonId);
  };

  return (
    <section className="seasons-panel" aria-label="Sezony i tabela ligowa">
      <h3>Sezony i tabela ligowa</h3>
      <div className="seasons-controls">
        <label>
          Sezon
          <select
            value={selectedSeasonId}
            onChange={(e) => handleSeasonChange(Number(e.target.value) || 1)}
          >
            {seasons.length > 0 ? (
              seasons.map((season) => (
                <option key={season.id} value={season.id}>
                  {season.name ?? `Sezon #${season.id}`}
                </option>
              ))
            ) : (
              <option value={selectedSeasonId}>Sezon #{selectedSeasonId}</option>
            )}
          </select>
        </label>
        <button
          type="button"
          onClick={() => void loadStandings(selectedSeasonId)}
          disabled={loading}
        >
          Odśwież
        </button>
      </div>

      {loading && <p role="status">Ładowanie tabeli ligowej...</p>}
      {error && <p role="alert">{error}</p>}

      {!loading && !error && (
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Zawodnik</th>
              <th>Pkt</th>
              <th>W</th>
              <th>P</th>
            </tr>
          </thead>
          <tbody>
            {standings.length === 0 ? (
              <tr>
                <td colSpan={5}>Brak wpisów w tabeli ligowej.</td>
              </tr>
            ) : (
              standings.map((row, idx) => (
                <tr key={`${row.fighter_id}-${idx}`}>
                  <td>{row.rank ?? idx + 1}</td>
                  <td>{row.fighter_name ?? `Zawodnik #${row.fighter_id}`}</td>
                  <td>{row.points ?? 0}</td>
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
