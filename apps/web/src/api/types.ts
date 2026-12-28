export interface ApiError {
  status: number;
  detail: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  account_id: number;
  player_id: number;
  username: string;
  status: string;
}

export interface RegisterAccountPayload {
  player_id: number;
  username: string;
  email: string;
  password: string;
}

export interface AccountResponse {
  id: number;
  player_id: number;
  username: string;
  email: string;
  status: string;
  created_at: string;
}

export interface Fighter {
  id: number;
  account_id: number;
  ring_name: string;
  weight_class: string;
  stance: string;
  wins?: number;
  losses?: number;
  draws?: number;
  rating?: number;
}

export interface CreateFighterPayload {
  account_id: number;
  ring_name: string;
  weight_class: string;
  stance?: string;
}

export interface Challenge {
  id: number;
  challenger_fighter_id: number;
  challenged_fighter_id: number;
  season_id?: number | null;
  status: "PENDING" | "ACCEPTED" | "DECLINED" | "COMPLETED" | string;
  fight_id?: number | null;
}

export interface CreateChallengePayload {
  challenger_fighter_id: number;
  challenged_fighter_id: number;
  season_id?: number;
}

export interface SimulateFightPayload {
  fighter_a_id: number;
  fighter_b_id: number;
  season_id?: number;
}

export interface FightResult {
  id: number;
  winner_id?: number | null;
  method?: string;
  rounds?: number;
  [key: string]: unknown;
}

export interface Season {
  id: number;
  name?: string;
  weight_class?: string;
  status?: string;
}

export interface SeasonStanding {
  fighter_id: number;
  ring_name?: string;
  points?: number;
  wins?: number;
  losses?: number;
  [key: string]: unknown;
}

