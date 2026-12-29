export type EngineVersion = "v1" | "v2";

export interface PhysiologyDelta {
  fighterId: string;
  staminaDelta?: number;
  fatigueDelta?: number;
  injuries?: string[];
}

export interface FightEvent {
  round?: number;
  timestampSec?: number;
  type: string;
  summary: string;
}

export interface FightReport {
  engine_version?: EngineVersion | string;
  winner_id?: string | null;
  stats?: Record<string, number | string>;
  round_scores?: Array<{ round: number; a: number; b: number }>;
  events?: FightEvent[];
  physiology_deltas?: PhysiologyDelta[];
  summary_log?: string[];
}

export interface AcceptChallengeResponse {
  challenge_id: string;
  status: string;
  engine_version_used: EngineVersion | string;
  report: FightReport;
}

export async function acceptChallenge(
  challengeId: string,
  options?: { engineVersion?: EngineVersion; signal?: AbortSignal }
): Promise<AcceptChallengeResponse> {
  const res = await fetch(`/api/challenges/${encodeURIComponent(challengeId)}/accept`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(
      options?.engineVersion ? { engine_version: options.engineVersion } : {}
    ),
    signal: options?.signal,
  });

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`Accept challenge failed (${res.status}): ${text || res.statusText}`);
  }

  return res.json();
}
