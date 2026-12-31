export interface WalletResponse {
  account_id: number;
  balance: number;
  currency?: string;
}

export interface WalletTransactionResponse {
  id: number;
  account_id: number;
  amount: number;
  kind?: string | null;
  reference_key?: string | null;
  created_at?: string;
}

const API_BASE =
  (import.meta as unknown as { env?: Record<string, string> }).env?.VITE_API_URL ??
  "http://127.0.0.1:8000";

export async function fetchWallet(accountId: number): Promise<WalletResponse> {
  const res = await fetch(`${API_BASE}/economy/wallets/${accountId}`);
  if (!res.ok) {
    throw new Error(`Wallet fetch failed (${res.status})`);
  }
  return res.json();
}

export async function fetchWalletTransactions(
  accountId: number,
  limit = 20,
): Promise<WalletTransactionResponse[]> {
  const res = await fetch(
    `${API_BASE}/economy/wallets/${accountId}/transactions?limit=${limit}`,
  );
  if (!res.ok) {
    throw new Error(`Wallet transactions fetch failed (${res.status})`);
  }
  return res.json();
}