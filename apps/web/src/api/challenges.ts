import type { ChallengeHistoryItem } from "../components/ChallengeHistoryList";

export async function fetchChallengeHistory(
  signal?: AbortSignal
): Promise<ChallengeHistoryItem[]> {
  const res = await fetch("/api/challenges/history", { signal });
  if (!res.ok) {
    throw new Error(`Błąd pobierania historii (${res.status})`);
  }
  return (await res.json()) as ChallengeHistoryItem[];
}
