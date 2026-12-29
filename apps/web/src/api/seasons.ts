export interface Season {
  id: number;
  name?: string;
  status?: string;
}

export interface SeasonStandingRow {
  fighter_id: number;
  fighter_name?: string;
  points?: number;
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

export async function fetchSeasons(): Promise<Season[]> {
  const res = await fetch(`${API_BASE}/seasons`);
  const data = await readJson<Season[] | { items?: Season[]; seasons?: Season[] }>(res);
  if (Array.isArray(data)) return data;
  if (Array.isArray(data.items)) return data.items;
  if (Array.isArray(data.seasons)) return data.seasons;
  return [];
}

export async function fetchSeasonStandings(seasonId: number): Promise<SeasonStandingRow[]> {
  const res = await fetch(`${API_BASE}/seasons/${seasonId}/standings`);
  const data = await readJson<
    SeasonStandingRow[] | { items?: SeasonStandingRow[]; standings?: SeasonStandingRow[] }
  >(res);
  if (Array.isArray(data)) return data;
  if (Array.isArray(data.items)) return data.items;
  if (Array.isArray(data.standings)) return data.standings;
  return [];
}
