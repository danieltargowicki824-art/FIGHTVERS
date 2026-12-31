import { useState, type FormEvent } from "react";
import {
  createChallenge,
  type ChallengeItemResponse,
} from "../api/challenges";

export interface ChallengeCreatePanelProps {
  onCreated?: (challenge: ChallengeItemResponse) => void;
}

export function ChallengeCreatePanel({ onCreated }: ChallengeCreatePanelProps) {
  const [challengerId, setChallengerId] = useState("1");
  const [challengedId, setChallengedId] = useState("2");
  const [rounds, setRounds] = useState("3");
  const [seed, setSeed] = useState("42");
  const [entryFee, setEntryFee] = useState("0");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);

    const challengerFighterId = Number(challengerId);
    const challengedFighterId = Number(challengedId);
    const parsedRounds = Number(rounds);
    const parsedSeed = Number(seed);
    const parsedEntryFee = Number(entryFee);

    if (
      !Number.isInteger(challengerFighterId) ||
      challengerFighterId <= 0 ||
      !Number.isInteger(challengedFighterId) ||
      challengedFighterId <= 0
    ) {
      setError("Podaj poprawne ID obu zawodników.");
      return;
    }

    if (!Number.isInteger(parsedEntryFee) || parsedEntryFee < 0) {
      setError("Wpisowe musi być liczbą całkowitą >= 0.");
      return;
    }

    setSubmitting(true);
    try {
      const created = await createChallenge({
        challenger_fighter_id: challengerFighterId,
        challenged_fighter_id: challengedFighterId,
        rounds: Number.isInteger(parsedRounds) ? parsedRounds : 3,
        seed: Number.isInteger(parsedSeed) ? parsedSeed : 42,
        entry_fee: parsedEntryFee,
      });
      onCreated?.(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nie udało się utworzyć wyzwania.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="challenge-create-panel">
      <h3>Nowe wyzwanie</h3>
      <form onSubmit={handleSubmit}>
        <label>
          Wyzywający (ID)
          <input
            type="number"
            min={1}
            value={challengerId}
            onChange={(e) => setChallengerId(e.target.value)}
          />
        </label>
        <label>
          Wyzywany (ID)
          <input
            type="number"
            min={1}
            value={challengedId}
            onChange={(e) => setChallengedId(e.target.value)}
          />
        </label>
        <label>
          Rundy
          <input
            type="number"
            min={1}
            max={5}
            value={rounds}
            onChange={(e) => setRounds(e.target.value)}
          />
        </label>
        <label>
          Seed
          <input
            type="number"
            min={0}
            value={seed}
            onChange={(e) => setSeed(e.target.value)}
          />
        </label>
        <label>
          Wpisowe (FV)
          <input
            type="number"
            min={0}
            value={entryFee}
            onChange={(e) => setEntryFee(e.target.value)}
          />
        </label>
        <button type="submit" disabled={submitting}>
          {submitting ? "Tworzenie..." : "Utwórz wyzwanie"}
        </button>
      </form>
      {error && <p role="alert">{error}</p>}
    </section>
  );
}