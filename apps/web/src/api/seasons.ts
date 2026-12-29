import { authHeaders } from "./auth";
export interface Season {
  id: number;
  name: string;
  weight_class: string;
  status: string;
  created_at: string;
}

export interface SeasonEntry {
  id: number;
  season_id: number;
  fighter_id: number;
  points: number;
  wins: number;
  draws: number;
  losses: number;
  joined_at: string;
}

const API_BASE = "/api";

async function readJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export async function fetchSeasons(weightClass?: string): Promise<Season[]> {
  const qs = weightClass ? `?weight_class=${encodeURIComponent(weightClass)}` : "";
  const res = await fetch(`${API_BASE}/seasons${qs}`);
  const data = await readJson<Season[] | { items?: Season[]; seasons?: Season[] }>(res);
  if (Array.isArray(data)) return data;
  if (Array.isArray(data.items)) return data.items;
  if (Array.isArray(data.seasons)) return data.seasons;
  return [];
}

export async function createSeason(name: string, weightClass: string): Promise<Season> {
  const res = await fetch(`${API_BASE}/seasons`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ name, weight_class: weightClass }),
  });
  return readJson<Season>(res);
}

export async function enrollFighterInSeason(
  seasonId: number,
  fighterId: number,
): Promise<SeasonEntry> {
  const res = await fetch(`${API_BASE}/seasons/${seasonId}/entries`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ fighter_id: fighterId }),
  });
  return readJson<SeasonEntry>(res);
}

export async function fetchSeasonStandings(seasonId: number): Promise<SeasonEntry[]> {
  const res = await fetch(`${API_BASE}/seasons/${seasonId}/standings`);
  const data = await readJson<SeasonEntry[] | { items?: SeasonEntry[]; standings?: SeasonEntry[] }>(
    res,
  );
  if (Array.isArray(data)) return data;
  if (Array.isArray(data.items)) return data.items;
  if (Array.isArray(data.standings)) return data.standings;
  return [];
}

