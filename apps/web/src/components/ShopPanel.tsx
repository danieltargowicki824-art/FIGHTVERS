import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

export interface ShopItem {
  sku: string;
  name: string;
  price: number;
  category: string;
}

interface ShopPanelProps {
  accountId: number;
  onPurchased?: () => void;
}

export function ShopPanel({ accountId, onPurchased }: ShopPanelProps) {
  const [items, setItems] = useState<ShopItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [buyingSku, setBuyingSku] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetch(`${API_BASE}/economy/shop/items`)
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return (await res.json()) as ShopItem[];
      })
      .then((data) => {
        if (active) setItems(data);
      })
      .catch((err: unknown) => {
        if (active) setStatusMessage(`Błąd katalogu: ${String(err)}`);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleBuy(sku: string) {
    setBuyingSku(sku);
    setStatusMessage(null);
    const idempotencyKey =
      typeof crypto !== "undefined" && "randomUUID" in crypto
        ? `shop-${accountId}-${sku}-${crypto.randomUUID()}`
        : `shop-${accountId}-${sku}-${Date.now()}`;

    try {
      const res = await fetch(`${API_BASE}/economy/shop/purchase`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          account_id: accountId,
          sku,
          quantity: 1,
          idempotency_key: idempotencyKey,
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (res.status === 409) {
        setStatusMessage("Za mało środków na koncie (409 Conflict).");
        return;
      }
      if (!res.ok) {
        setStatusMessage(`Błąd zakupu (${res.status}): ${body?.detail ?? "nieznany"}`);
        return;
      }
      setStatusMessage(`Kupiono ${body.sku} za ${body.total_cost} FV.`);
      onPurchased?.();
    } catch (err: unknown) {
      setStatusMessage(`Błąd sieci: ${String(err)}`);
    } finally {
      setBuyingSku(null);
    }
  }

  return (
    <section data-testid="shop-panel">
      <h3>Sklep</h3>
      {loading && <p>Ładowanie katalogu…</p>}
      {statusMessage && <p role="status">{statusMessage}</p>}
      <ul>
        {(Array.isArray(items) ? items : []).map((item) => (
          <li key={item.sku}>
            <strong>{item.name}</strong> ({item.category}) — {item.price} FV{" "}
            <button
              type="button"
              disabled={buyingSku === item.sku}
              onClick={() => handleBuy(item.sku)}
            >
              {buyingSku === item.sku ? "Kupowanie…" : "Kup"}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}