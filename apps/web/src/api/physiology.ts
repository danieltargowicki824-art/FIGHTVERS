import { authHeaders } from "./auth";
export interface PhysiologyState {
  fighter_id: number;
  stamina_current: number;
  stamina_max: number;
  bonus_stamina_capacity: number;
  fatigue: number;
  conditioning: number;
  level: number;
  exp: number;
  technical_skill: number;
  strength_skill: number;
  speed_skill: number;
  endurance_skill: number;
  mental_skill: number;
}

export interface TrainingSessionResponse {
  id: number;
  fighter_id: number;
  training_type: string;
  status: string;
  duration_seconds: number;
  exp_gain: number;
  injury_triggered: boolean;
}

const API_BASE = "/api";

async function readJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export async function fetchPhysiology(fighterId: number): Promise<PhysiologyState> {
  const res = await fetch(`${API_BASE}/physiology/${fighterId}`);
  return readJson<PhysiologyState>(res);
}

export async function tickPhysiology(fighterId: number): Promise<PhysiologyState> {
  const res = await fetch(`${API_BASE}/physiology/${fighterId}/tick`, {
    method: "POST",
  });
  return readJson<PhysiologyState>(res);
}

export async function startTraining(
  fighterId: number,
  trainingType = "cardio",
  idempotencyKey?: string,
): Promise<TrainingSessionResponse> {
  const key =
    idempotencyKey ??
    `train-${fighterId}-${trainingType}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  const res = await fetch(`${API_BASE}/physiology/${fighterId}/trainings/start`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({
      training_type: trainingType,
      idempotency_key: key,
    }),
  });
  return readJson<TrainingSessionResponse>(res);
}

