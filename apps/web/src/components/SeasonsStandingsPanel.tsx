import { useEffect, useState } from "react";
import {
  fetchSeasonStandings,
  fetchSeasons,
  type Season,
  type SeasonEntry,
} from "../api/seasons";

export function SeasonsStandingsPanel() {
  const [seasons, setSeasons] = useState<Season[]>([]);
  const [selectedSeasonId, setSelectedSeasonId] = useState<number | null>(null);
  const [standings, setStandings] = useState<SeasonEntry[]>([]);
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
    setLoading(true);
    setError(null);

    fetchSeasons()
      .then((list) => {
        if (!active) return;
        setSeasons(list);
        if (list.length > 0) {
          const firstId = list[0].id;
          setSelectedSeasonId(firstId);
          void loadStandings(firstId);
        } else {
          setSelectedSeasonId(null);
          setStandings([]);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (!active) return;
        const msg = err instanceof Error ? err.message : "Nieznany błąd";
        setError(`Błąd ładowania sezonów (${msg})`);
        setLoading(false);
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
            value={selectedSeasonId ?? ""}
            disabled={seasons.length === 0}
            onChange={(e) => handleSeasonChange(Number(e.target.value))}
          >
            {seasons.length === 0 ? (
              <option value="">Brak sezonów</option>
            ) : (
              seasons.map((season) => (
                <option key={season.id} value={season.id}>
                  {season.name} ({season.weight_class})
                </option>
              ))
            )}
          </select>
        </label>
        <button
          type="button"
          onClick={() => selectedSeasonId !== null && void loadStandings(selectedSeasonId)}
          disabled={loading || selectedSeasonId === null}
        >
          Odśwież
        </button>
      </div>

      {loading && <p role="status">Ładowanie tabeli ligowej...</p>}
      {error && <p role="alert">{error}</p>}

      {!loading && !error && seasons.length === 0 && (
        <p role="status">Brak aktywnych sezonów w bazie.</p>
      )}

      {!loading && !error && seasons.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Zawodnik</th>
              <th>Pkt</th>
              <th>W</th>
              <th>R</th>
              <th>P</th>
            </tr>
          </thead>
          <tbody>
            {standings.length === 0 ? (
              <tr>
                <td colSpan={6}>Brak wpisów w tabeli ligowej.</td>
              </tr>
            ) : (
              standings.map((row, idx) => (
                <tr key={row.id}>
                  <td>{idx + 1}</td>
                  <td>Zawodnik #{row.fighter_id}</td>
                  <td>{row.points}</td>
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
