export interface LeaderboardEntry {
  fighter_id: number;
  fighter_name?: string;
  rating?: number;
  elo?: number;
  wins?: number;
  losses?: number;
  rank?: number;
}

const API_BASE = "/api";

async function readJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export async function fetchLeaderboard(): Promise<LeaderboardEntry[]> {
  const res = await fetch(`${API_BASE}/fighters/leaderboard`);
  const data = await readJson<
    LeaderboardEntry[] | { items?: LeaderboardEntry[]; leaderboard?: LeaderboardEntry[] }
  >(res);
  if (Array.isArray(data)) return data;
  if (Array.isArray(data.items)) return data.items;
  if (Array.isArray(data.leaderboard)) return data.leaderboard;
  return [];
}
