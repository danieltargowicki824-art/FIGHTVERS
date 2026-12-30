import { useEffect, useState, type FormEvent } from "react";
import {
  createSeason,
  enrollFighterInSeason,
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
  const [notice, setNotice] = useState<string | null>(null);

  const [newSeasonName, setNewSeasonName] = useState("Sezon 1");
  const [newSeasonWeightClass, setNewSeasonWeightClass] = useState("M_LW");
  const [enrollFighterId, setEnrollFighterId] = useState(1);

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

  const loadSeasons = async (preferredId?: number) => {
    setLoading(true);
    setError(null);
    try {
      const list = await fetchSeasons();
      setSeasons(list);
      if (list.length > 0) {
        const target =
          preferredId !== undefined && list.some((s) => s.id === preferredId)
            ? preferredId
            : list[0].id;
        setSelectedSeasonId(target);
        await loadStandings(target);
      } else {
        setSelectedSeasonId(null);
        setStandings([]);
        setLoading(false);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Nieznany błąd";
      setError(`Błąd ładowania sezonów (${msg})`);
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadSeasons();
  }, []);

  const handleSeasonChange = (seasonId: number) => {
    setSelectedSeasonId(seasonId);
    void loadStandings(seasonId);
  };

  const handleCreateSeason = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      const created = await createSeason(newSeasonName.trim(), newSeasonWeightClass.trim());
      setNotice(`Utworzono sezon #${created.id} (${created.name}).`);
      await loadSeasons(created.id);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Nieznany błąd";
      setError(`Błąd tworzenia sezonu (${msg})`);
    }
  };

  const handleEnroll = async (e: FormEvent) => {
    e.preventDefault();
    if (selectedSeasonId === null) return;
    setError(null);
    setNotice(null);
    try {
      await enrollFighterInSeason(selectedSeasonId, enrollFighterId);
      setNotice(`Zapisano zawodnika #${enrollFighterId} do sezonu #${selectedSeasonId}.`);
      await loadStandings(selectedSeasonId);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Nieznany błąd";
      setError(`Błąd zapisu do sezonu (${msg})`);
    }
  };

  return (
    <section className="seasons-panel" aria-label="Sezony i tabela ligowa">
      <div className="panel-head"><h3>Sezony i tabela ligowa</h3><span className="badge">v0.5.0</span></div>

      <form onSubmit={(e) => void handleCreateSeason(e)}>
        <label>
          Nazwa sezonu
          <input
            type="text"
            minLength={3}
            required
            value={newSeasonName}
            onChange={(e) => setNewSeasonName(e.target.value)}
          />
        </label>
        <label>
          Kategoria wagowa
          <input
            type="text"
            minLength={2}
            required
            value={newSeasonWeightClass}
            onChange={(e) => setNewSeasonWeightClass(e.target.value)}
          />
        </label>
        <button type="submit" disabled={loading}>
          Utwórz sezon
        </button>
      </form>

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

      {selectedSeasonId !== null && (
        <form onSubmit={(e) => void handleEnroll(e)}>
          <label>
            Zawodnik (ID)
            <input
              type="number"
              min={1}
              value={enrollFighterId}
              onChange={(e) => setEnrollFighterId(Number(e.target.value) || 1)}
            />
          </label>
          <button type="submit" disabled={loading}>
            Zapisz do sezonu
          </button>
        </form>
      )}

      {loading && <p role="status">Ładowanie tabeli ligowej...</p>}
      {notice && <p role="status">{notice}</p>}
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


