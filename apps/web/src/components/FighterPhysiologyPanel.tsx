import { useEffect, useState } from "react";
import {
  fetchPhysiology,
  startTraining,
  tickPhysiology,
  type PhysiologyState,
} from "../api/physiology";

interface Props {
  fighterId?: number;
}

export function FighterPhysiologyPanel({ fighterId = 1 }: Props) {
  const [selectedId, setSelectedId] = useState<number>(fighterId);
  const [state, setState] = useState<PhysiologyState | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = async (id: number) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchPhysiology(id);
      setState(data);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Nieznany błąd";
      setError(`Błąd fizjologii (${msg})`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load(selectedId);
  }, [selectedId]);

  const handleTick = async () => {
    setError(null);
    setNotice(null);
    try {
      const data = await tickPhysiology(selectedId);
      setState(data);
      setNotice("Wykonano tick fizjologii.");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Nieznany błąd";
      setError(`Błąd ticka (${msg})`);
    }
  };

  const handleStartTraining = async () => {
    setError(null);
    setNotice(null);
    try {
      const session = await startTraining(selectedId, "cardio");
      setNotice(`Rozpoczęto trening #${session.id} (${session.training_type}).`);
      await load(selectedId);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Nieznany błąd";
      setError(`Błąd treningu (${msg})`);
    }
  };

  return (
    <section className="physiology-panel" aria-label="Fizjologia zawodnika">
      <h3>Fizjologia i treningi</h3>
      <div className="physiology-controls">
        <label>
          Zawodnik (ID)
          <input
            type="number"
            min={1}
            value={selectedId}
            onChange={(e) => setSelectedId(Number(e.target.value) || 1)}
          />
        </label>
        <button type="button" onClick={() => void load(selectedId)} disabled={loading}>
          Odśwież
        </button>
        <button type="button" onClick={() => void handleTick()} disabled={loading}>
          Tick czasu
        </button>
        <button type="button" onClick={() => void handleStartTraining()} disabled={loading}>
          Start treningu
        </button>
      </div>

      {loading && <p role="status">Ładowanie fizjologii...</p>}
      {notice && <p role="status">{notice}</p>}
      {error && <p role="alert">{error}</p>}

      {state && (
        <dl>
          <dt>ID zawodnika</dt>
          <dd>{state.fighter_id}</dd>
          <dt>Poziom / EXP</dt>
          <dd>
            Lv.{state.level} ({state.exp} EXP)
          </dd>
          <dt>Stamina</dt>
          <dd>
            {state.stamina_current} / {state.stamina_max}
          </dd>
          <dt>Zmęczenie</dt>
          <dd>{state.fatigue}</dd>
          <dt>Kondycja</dt>
          <dd>{state.conditioning}</dd>
        </dl>
      )}
      {state && (
        <div className="physiology-bars" aria-label="Wskaźniki fizjologii">
          <div className="stat-meter">
            <div className="stat-meter-label">
              <span>Stamina</span>
              <span>{state.stamina} / {state.max_stamina ?? 100}</span>
            </div>
            <div className="stat-meter-track">
              <div
                className="stat-meter-fill stat-meter-fill--stamina"
                style={{
                  width: `${Math.max(0, Math.min(100, (state.stamina / (state.max_stamina ?? 100)) * 100))}%`,
                }}
              />
            </div>
          </div>
          <div className="stat-meter">
            <div className="stat-meter-label">
              <span>Kondycja</span>
              <span>{state.condition ?? 0}</span>
            </div>
            <div className="stat-meter-track">
              <div
                className="stat-meter-fill stat-meter-fill--condition"
                style={{ width: `${Math.max(0, Math.min(100, state.condition ?? 0))}%` }}
              />
            </div>
          </div>
          <div className="stat-meter">
            <div className="stat-meter-label">
              <span>Zmęczenie</span>
              <span>{state.fatigue ?? 0}</span>
            </div>
            <div className="stat-meter-track">
              <div
                className="stat-meter-fill stat-meter-fill--fatigue"
                style={{ width: `${Math.max(0, Math.min(100, state.fatigue ?? 0))}%` }}
              />
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

