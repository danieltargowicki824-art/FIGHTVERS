import type {
  AccountResponse,
  ApiError,
  Challenge,
  CreateChallengePayload,
  CreateFighterPayload,
  Fighter,
  FightResult,
  LoginResponse,
  RegisterAccountPayload,
  Season,
  SeasonStanding,
  SimulateFightPayload,
} from "./types";

export type { ApiError } from "./types";

export interface FightverseClientOptions {
  baseUrl?: string;
  token?: string | null;
  onUnauthorized?: () => void;
}

export class FightverseApiClient {
  private readonly baseUrl: string;
  private token: string | null;
  private readonly onUnauthorized?: () => void;

  constructor(options: FightverseClientOptions | string = {}) {
    if (typeof options === "string") {
      this.baseUrl = options.replace(/\/$/, "");
      this.token = null;
      return;
    }
    this.baseUrl = (options.baseUrl ?? "http://127.0.0.1:8000").replace(/\/$/, "");
    this.token = options.token ?? null;
    this.onUnauthorized = options.onUnauthorized;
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
      if (res.status === 401) {
        this.token = null;
        this.onUnauthorized?.();
      }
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
    return this.request<AccountResponse>("/auth/accounts/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  login(identifier: string, password: string) {
    return this.request<LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ identifier, password }),
    });
  }

  listLeaderboard(weightClass?: string, limit = 20) {
    const params = new URLSearchParams({ limit: String(limit) });
    if (weightClass) params.set("weight_class", weightClass);
    return this.request<Fighter[]>(`/fighters/leaderboard?${params.toString()}`);
  }

  listAccountFighters(accountId: number) {
    return this.request<Fighter[]>(`/fighters/account/${accountId}`);
  }

  createFighter(payload: CreateFighterPayload) {
    return this.request<Fighter>("/fighters", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  listChallenges(fighterId?: number) {
    const q = fighterId !== undefined ? `?fighter_id=${fighterId}` : "";
    return this.request<Challenge[]>(`/challenges${q}`);
  }

  createChallenge(payload: CreateChallengePayload) {
    return this.request<Challenge>("/challenges", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  acceptChallenge(challengeId: number) {
    return this.request<Challenge>(`/challenges/${challengeId}/accept`, {
      method: "POST",
    });
  }

  declineChallenge(challengeId: number) {
    return this.request<Challenge>(`/challenges/${challengeId}/decline`, {
      method: "POST",
    });
  }

  simulateFight(payload: SimulateFightPayload) {
    return this.request<FightResult>("/fights/simulate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  listSeasons(weightClass?: string) {
    const q = weightClass ? `?weight_class=${encodeURIComponent(weightClass)}` : "";
    return this.request<Season[]>(`/seasons${q}`);
  }

  enrollSeason(seasonId: number, fighterId: number) {
    return this.request<Record<string, unknown>>(`/seasons/${seasonId}/enroll`, {
      method: "POST",
      body: JSON.stringify({ fighter_id: fighterId }),
    });
  }

  getSeasonStandings(seasonId: number) {
    return this.request<SeasonStanding[]>(`/seasons/${seasonId}/standings`);
  }
}

