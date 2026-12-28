export interface ApiError {
  status: number;
  detail: string;
}

export interface RegisterAccountPayload {
  player_id: number;
  username: string;
  email: string;
  password: string;
}

export interface CreateFighterPayload {
  account_id: number;
  ring_name: string;
  weight_class: string;
  stance?: string;
}

export interface CreateChallengePayload {
  challenger_fighter_id: number;
  defender_fighter_id: number;
  season_id?: number;
}

export interface SimulateFightPayload {
  fighter_a_id: number;
  fighter_b_id: number;
  season_id?: number;
}

export class FightverseApiClient {
  private readonly baseUrl: string;
  private token: string | null;

  constructor(baseUrl = "http://127.0.0.1:8000", token: string | null = null) {
    this.baseUrl = baseUrl.replace(/\/$/, "");
    this.token = token;
  }

  setToken(token: string | null): void {
    this.token = token;
  }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers);
    headers.set("Content-Type", "application/json");
    if (this.token) {
      headers.set("Authorization", `Bearer ${this.token}`);
    }

    const res = await fetch(`${this.baseUrl}${path}`, { ...init, headers });
    const text = await res.text();
    const data = text ? JSON.parse(text) : null;

    if (!res.ok) {
      const detail =
        typeof data?.detail === "string"
          ? data.detail
          : Array.isArray(data?.detail)
            ? data.detail.map((item: { msg?: string }) => item.msg ?? "Validation error").join("; ")
            : `HTTP ${res.status}`;
      const err: ApiError = { status: res.status, detail };
      throw err;
    }

    return data as T;
  }

  createPlayer() {
    return this.request<{ id: number; created_at: string }>("/auth/players", {
      method: "POST",
    });
  }

  registerAccount(payload: RegisterAccountPayload) {
    return this.request<{
      id: number;
      player_id: number;
      username: string;
      email: string;
      status: string;
      created_at: string;
    }>("/auth/accounts/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  login(identifier: string, password: string) {
    return this.request<{
      access_token: string;
      token_type: string;
      account_id: number;
      player_id: number;
      username: string;
      status: string;
    }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ identifier, password }),
    });
  }

  listLeaderboard(weightClass?: string, limit = 20) {
    const params = new URLSearchParams({ limit: String(limit) });
    if (weightClass) params.set("weight_class", weightClass);
    return this.request<Array<Record<string, unknown>>>(`/fighters/leaderboard?${params.toString()}`);
  }

  listAccountFighters(accountId: number) {
    return this.request<Array<Record<string, unknown>>>(`/fighters/account/${accountId}`);
  }

  createFighter(payload: CreateFighterPayload) {
    return this.request<Record<string, unknown>>("/fighters", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  listChallenges(fighterId?: number) {
    const q = fighterId !== undefined ? `?fighter_id=${fighterId}` : "";
    return this.request<Array<Record<string, unknown>>>(`/challenges${q}`);
  }

  createChallenge(payload: CreateChallengePayload) {
    return this.request<Record<string, unknown>>("/challenges", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  acceptChallenge(challengeId: number) {
    return this.request<Record<string, unknown>>(`/challenges/${challengeId}/accept`, {
      method: "POST",
    });
  }

  declineChallenge(challengeId: number) {
    return this.request<Record<string, unknown>>(`/challenges/${challengeId}/decline`, {
      method: "POST",
    });
  }

  simulateFight(payload: SimulateFightPayload) {
    return this.request<Record<string, unknown>>("/fights/simulate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  listSeasons(weightClass?: string) {
    const q = weightClass ? `?weight_class=${encodeURIComponent(weightClass)}` : "";
    return this.request<Array<Record<string, unknown>>>(`/seasons${q}`);
  }

  enrollSeason(seasonId: number, fighterId: number) {
    return this.request<Record<string, unknown>>(`/seasons/${seasonId}/enroll`, {
      method: "POST",
      body: JSON.stringify({ fighter_id: fighterId }),
    });
  }

  getSeasonStandings(seasonId: number) {
    return this.request<Array<Record<string, unknown>>>(`/seasons/${seasonId}/standings`);
  }
}
