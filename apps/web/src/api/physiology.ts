export interface PhysiologyState {
  fighter_id: number;
  stamina?: number;
  fatigue?: number;
  condition?: number;
  status?: string;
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

export async function startTraining(fighterId: number, focus = "cardio"): Promise<unknown> {
  const res = await fetch(`${API_BASE}/trainings/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ fighter_id: fighterId, focus }),
  });
  return readJson<unknown>(res);
}
