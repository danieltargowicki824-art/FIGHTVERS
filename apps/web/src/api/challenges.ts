import { authHeaders } from "./auth";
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

interface BackendChallengeItem {
  id: number | string;
  challenger_fighter_id?: number;
  challenged_fighter_id?: number;
  seed?: number;
  rounds?: number;
  entry_fee?: number;
  status: string;
  fight_id?: number | null;
  created_at?: string;
  engine_version_used?: "v1" | "v2" | string;
  requested_engine?: EngineVersion;
  winner_id?: string | number | null;
}

export async function acceptChallenge(
  challengeId: string,
  options?: { engine_version?: EngineVersion; signal?: AbortSignal }
): Promise<AcceptChallengeResponse> {
  const res = await fetch(`/api/challenges/${encodeURIComponent(challengeId)}/accept`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({
      engine_version: options?.engine_version === "auto" || !options?.engine_version
        ? null
        : options.engine_version,
    }),
    signal: options?.signal,
  });

  if (!res.ok) {
    throw new Error(`Błąd akceptacji wyzwania (${res.status})`);
  }

  return (await res.json()) as AcceptChallengeResponse;
}

export async function fetchChallengeHistory(
  signal?: AbortSignal,
  fighterId?: number
): Promise<ChallengeHistoryItem[]> {
  const query = fighterId !== undefined ? `?fighter_id=${encodeURIComponent(String(fighterId))}` : "";
  const res = await fetch(`/api/challenges${query}`, { signal });
  if (!res.ok) {
    throw new Error(`Błąd pobierania historii (${res.status})`);
  }

  const data = (await res.json()) as BackendChallengeItem[];
  return data.map((item) => ({
    ...item,
    challenge_id: String(item.id),
    status: item.status,
    engine_version_used: item.engine_version_used ?? "v1",
  })) as ChallengeHistoryItem[];
}

export interface CreateChallengeRequest {
  challenger_fighter_id: number;
  challenged_fighter_id: number;
  seed?: number;
  rounds?: number;
  entry_fee?: number;
}

export interface ChallengeItemResponse {
  id: number;
  challenger_fighter_id: number;
  challenged_fighter_id: number;
  seed: number;
  rounds: number;
  entry_fee?: number;
  status: string;
  fight_id: number | null;
  created_at: string;
}

export async function createChallenge(
  payload: CreateChallengeRequest,
  signal?: AbortSignal
): Promise<ChallengeItemResponse> {
  const res = await fetch("/api/challenges", {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({
      challenger_fighter_id: payload.challenger_fighter_id,
      challenged_fighter_id: payload.challenged_fighter_id,
      seed: payload.seed ?? 42,
      rounds: payload.rounds ?? 3,
      entry_fee: payload.entry_fee ?? 0,
    }),
    signal,
  });

  if (!res.ok) {
    throw new Error(`Błąd tworzenia wyzwania (${res.status})`);
  }

  return (await res.json()) as ChallengeItemResponse;
}

