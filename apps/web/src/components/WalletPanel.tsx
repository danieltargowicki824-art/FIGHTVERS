import { useEffect, useState } from "react";
import {
  fetchWallet,
  fetchWalletTransactions,
  type WalletResponse,
  type WalletTransactionResponse,
} from "../lib/economyApi";

interface WalletPanelProps {
  accountId: number;
  refreshToken?: number;
}

const TX_LABELS: Record<string, string> = {
  PURSE: "Nagroda z walki",
  ENTRY_FEE: "Wpisowe",
  REFUND: "Zwrot wpisowego",
  ENTRY_FEE_REFUND: "Zwrot wpisowego",
  PAYOUT: "Wypłata puli",
  ENTRY_FEE_PAYOUT: "Wypłata puli",
};

function formatTxKind(kind?: string | null): string {
  if (!kind) return "Transakcja";
  const normalized = kind.toUpperCase();
  return TX_LABELS[normalized] ?? kind;
}

export function WalletPanel({ accountId, refreshToken = 0 }: WalletPanelProps) {
  const [wallet, setWallet] = useState<WalletResponse | null>(null);
  const [txs, setTxs] = useState<WalletTransactionResponse[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);

    Promise.all([fetchWallet(accountId), fetchWalletTransactions(accountId, 10)])
      .then(([w, list]) => {
        if (!active) return;
        setWallet(w);
        setTxs(list);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load wallet");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [accountId, refreshToken]);

  return (
    <section data-testid="wallet-panel" className="wallet-panel">
      <header className="wallet-header">
        <h3>Portfel #{accountId}</h3>
        <strong data-testid="wallet-balance">
          {loading ? "..." : wallet ? `${wallet.balance} ${wallet.currency ?? "FV"}` : "—"}
        </strong>
      </header>
      {error ? <p role="alert">{error}</p> : null}
      <ul data-testid="wallet-transactions">
        {(Array.isArray(txs) ? txs : []).map((tx) => {
          const rawKind = tx.kind ?? "Transakcja";
          return (
            <li key={tx.id} data-tx-kind={rawKind}>
              <span>{formatTxKind(tx.kind)}</span>
              <strong>{tx.amount > 0 ? `+${tx.amount}` : tx.amount}</strong>
            </li>
          );
        })}
        {!loading && !error && txs.length === 0 ? (
          <li>Brak transakcji</li>
        ) : null}
      </ul>
    </section>
  );
}