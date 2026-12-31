import { useMemo, useState } from "react";

export type EngineFilter = "all" | "auto" | "v1" | "v2";

export interface ChallengeHistoryItem {
  challenge_id: string;
  entry_fee?: number;
  status: string;
  requested_engine?: "auto" | "v1" | "v2";
  engine_version_used: "v1" | "v2";
  fallback_from?: "v2";
  winner_id?: string | null;
}

interface ChallengeHistoryListProps {
  items: ChallengeHistoryItem[];
  onSelectChallenge?: (challengeId: string) => void;
}

export function ChallengeHistoryList({
  items,
  onSelectChallenge,
}: ChallengeHistoryListProps) {
  const [filter, setFilter] = useState<EngineFilter>("all");

  const filtered = useMemo(() => {
    if (filter === "all") return items;
    if (filter === "auto") {
      return items.filter((item) => (item.requested_engine ?? "auto") === "auto");
    }
    return items.filter((item) => item.engine_version_used === filter);
  }, [items, filter]);

  return (
    <section className="challenge-history">
      <header>
        <h3>Historia wyzwań</h3>
        <div role="group" aria-label="Filtr silnika">
          {(["all", "auto", "v2", "v1"] as EngineFilter[]).map((engine) => (
            <button
              key={engine}
              type="button"
              aria-pressed={filter === engine}
              onClick={() => setFilter(engine)}
            >
              {engine === "all" ? "Wszystkie" : engine}
            </button>
          ))}
        </div>
      </header>

      {filtered.length === 0 ? (
        <p>Brak wyzwań dla wybranego filtra.</p>
      ) : (
        <ul>
          {filtered.map((item) => (
            <li key={item.challenge_id}>
              <span>{item.challenge_id}</span>
              {(item.entry_fee ?? 0) > 0 && <span>Wpisowe: {item.entry_fee} FV</span>}
              <span>Silnik: {item.engine_version_used}</span>
              {item.fallback_from && (
                <span role="status">fallback z {item.fallback_from}</span>
              )}
              {item.winner_id && <span>Zwycięzca: {item.winner_id}</span>}
              {onSelectChallenge && (
                <button
                  type="button"
                  onClick={() => onSelectChallenge(item.challenge_id)}
                >
                  Otwórz
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
