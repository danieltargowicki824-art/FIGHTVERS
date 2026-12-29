import type { ChallengeHistoryItem } from "../components/ChallengeHistoryList";

export type EngineVersion = "auto" | "v1" | "v2";

export interface RoundScore {
  round?: number;
  a?: number | string;
  b?: number | string;
  fighter_a?: number;
  fighter_b?: number;
  [key: string]: unknown;
}

export interface PhysiologyDelta {
  fighterId: string;
  staminaDelta?: number;
  injuries?: unknown[];
  [key: string]: unknown;
}

export interface FightEvent {
  type?: string;
  round?: number;
  summary?: string;
  description?: string;
  [key: string]: unknown;
}

export interface FightReport {
  engine_version?: "v1" | "v2" | string;
  winner_id?: string | null;
  round_scores?: RoundScore[];
  physiology_deltas?: PhysiologyDelta[];
  events?: FightEvent[];
  summary_log?: string[];
  [key: string]: unknown;
}

export interface AcceptChallengeResponse {
  challenge_id: string;
  status: string;
  requested_engine?: EngineVersion;
  engine_version_used: "v1" | "v2" | string;
  fallback_from?: "v2" | string;
  report?: FightReport;
}

export async function acceptChallenge(
  challengeId: string,
  options?: { engine_version?: EngineVersion; signal?: AbortSignal }
): Promise<AcceptChallengeResponse> {
  const res = await fetch(`/api/challenges/${encodeURIComponent(challengeId)}/accept`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      engine_version: options?.engine_version ?? "auto",
    }),
    signal: options?.signal,
  });

  if (!res.ok) {
    throw new Error(`Błąd akceptacji wyzwania (${res.status})`);
  }

  return (await res.json()) as AcceptChallengeResponse;
}

export async function fetchChallengeHistory(
  signal?: AbortSignal
): Promise<ChallengeHistoryItem[]> {
  const res = await fetch("/api/challenges/history", { signal });
  if (!res.ok) {
    throw new Error(`Błąd pobierania historii (${res.status})`);
  }
  return (await res.json()) as ChallengeHistoryItem[];
}
