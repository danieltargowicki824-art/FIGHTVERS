import { useEffect, useRef, useState } from "react";
import {
  ChallengeHistoryList,
  type ChallengeHistoryItem,
} from "./ChallengeHistoryList";

export interface ChallengeHistoryFetcher {
  (): Promise<ChallengeHistoryItem[]>;
}

interface ChallengeHistorySectionProps {
  loadHistory: ChallengeHistoryFetcher;
  onSelectChallenge?: (challengeId: string) => void;
  onHistoryLoaded?: (items: ChallengeHistoryItem[]) => void;
}

export function ChallengeHistorySection({
  loadHistory,
  onSelectChallenge,
  onHistoryLoaded,
}: ChallengeHistorySectionProps) {
  const [items, setItems] = useState<ChallengeHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const onHistoryLoadedRef = useRef(onHistoryLoaded);
  onHistoryLoadedRef.current = onHistoryLoaded;

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);

    loadHistory()
      .then((data) => {
        if (!active) return;
        setItems(data);
        onHistoryLoadedRef.current?.(data);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Nie udało się pobrać historii.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [loadHistory]);

  if (loading) {
    return <p role="status">Ładowanie historii wyzwań...</p>;
  }

  if (error) {
    return <p role="alert">{error}</p>;
  }

  return (
    <ChallengeHistoryList
      items={items}
      onSelectChallenge={onSelectChallenge}
    />
  );
}