export interface ApiError {
  status: number;
  detail: string;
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

  listSeasons(weightClass?: string) {
    const q = weightClass ? `?weight_class=${encodeURIComponent(weightClass)}` : "";
    return this.request<Array<Record<string, unknown>>>(`/seasons${q}`);
  }

  listChallenges(fighterId?: number) {
    const q = fighterId !== undefined ? `?fighter_id=${fighterId}` : "";
    return this.request<Array<Record<string, unknown>>>(`/challenges${q}`);
  }
}
