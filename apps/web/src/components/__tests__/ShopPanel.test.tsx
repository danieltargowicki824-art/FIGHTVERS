import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ShopPanel } from "../ShopPanel";

describe("ShopPanel", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it("renders catalog, buys with idempotency_key, and triggers onPurchased", async () => {
    const onPurchased = vi.fn();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [
          { sku: "TONIC_SMALL", name: "Small Tonic", price: 100, category: "consumable" },
        ],
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 201,
        json: async () => ({ sku: "TONIC_SMALL", total_cost: 100 }),
      });

    vi.stubGlobal("fetch", fetchMock);

    render(<ShopPanel accountId={7} onPurchased={onPurchased} />);

    await waitFor(() => expect(screen.getByText("Small Tonic")).toBeTruthy());
    fireEvent.click(screen.getByRole("button", { name: "Kup" }));

    await waitFor(() => expect(onPurchased).toHaveBeenCalledTimes(1));
    expect(fetchMock).toHaveBeenCalledTimes(2);
    const purchaseInit = fetchMock.mock.calls[1][1] as RequestInit;
    const body = JSON.parse(String(purchaseInit.body));
    expect(body.account_id).toBe(7);
    expect(body.sku).toBe("TONIC_SMALL");
    expect(typeof body.idempotency_key).toBe("string");
    expect(body.idempotency_key.length).toBeGreaterThan(0);
  });

  it("shows 409 message on insufficient balance", async () => {
    const onPurchased = vi.fn();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [
          { sku: "RING_PASS", name: "Ring Pass", price: 500, category: "pass" },
        ],
      })
      .mockResolvedValueOnce({
        ok: false,
        status: 409,
        json: async () => ({ detail: "Insufficient balance" }),
      });

    vi.stubGlobal("fetch", fetchMock);

    render(<ShopPanel accountId={7} onPurchased={onPurchased} />);

    await waitFor(() => expect(screen.getByText("Ring Pass")).toBeTruthy());
    fireEvent.click(screen.getByRole("button", { name: "Kup" }));

    await waitFor(() =>
      expect(screen.getByRole("status").textContent ?? "").toMatch(/409/i)
    );
    expect(onPurchased).not.toHaveBeenCalled();
  });
});