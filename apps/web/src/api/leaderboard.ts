export interface FighterLeaderboardEntry {
  id: number;
  account_id: number;
  ring_name: string;
  gender: string;
  weight_class: string;
  stance: string;
  wins: number;
  losses: number;
  draws: number;
}

const API_BASE = "/api";

async function readJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export async function fetchLeaderboard(params?: {
  weightClass?: string;
  limit?: number;
}): Promise<FighterLeaderboardEntry[]> {
  const search = new URLSearchParams();
  if (params?.weightClass) search.set("weight_class", params.weightClass);
  if (params?.limit) search.set("limit", String(params.limit));
  const qs = search.toString() ? `?${search.toString()}` : "";

  const res = await fetch(`${API_BASE}/fighters/leaderboard${qs}`);
  const data = await readJson<
    FighterLeaderboardEntry[] | { items?: FighterLeaderboardEntry[]; leaderboard?: FighterLeaderboardEntry[] }
  >(res);
  if (Array.isArray(data)) return data;
  if (Array.isArray(data.items)) return data.items;
  if (Array.isArray(data.leaderboard)) return data.leaderboard;
  return [];
}
