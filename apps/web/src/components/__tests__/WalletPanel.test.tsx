import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { WalletPanel } from "../WalletPanel";

describe("WalletPanel", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("renders balance and transactions, then refreshes on refreshToken change", async () => {
    let callCount = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/transactions")) {
          return new Response(
            JSON.stringify([
              { id: 1, account_id: 7, amount: 750, kind: "PURSE" },
              { id: 2, account_id: 7, amount: -100, kind: "ENTRY_FEE" },
              { id: 3, account_id: 7, amount: 100, kind: "ENTRY_FEE_REFUND" },
            ]),
            { status: 200, headers: { "Content-Type": "application/json" } },
          );
        }
        callCount += 1;
        const balance = callCount === 1 ? 500 : 1250;
        return new Response(
          JSON.stringify({ account_id: 7, balance, currency: "FV" }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }),
    );

    const { rerender } = render(<WalletPanel accountId={7} refreshToken={0} />);

    await waitFor(() => {
      expect(screen.getByTestId("wallet-balance").textContent).toBe("500 FV");
    });
    const txText = screen.getByTestId("wallet-transactions").textContent ?? "";
    expect(txText).toContain("Nagroda z walki");
    expect(txText).toContain("Wpisowe");
    expect(txText).toContain("Zwrot wpisowego");

    rerender(<WalletPanel accountId={7} refreshToken={1} />);

    await waitFor(() => {
      expect(screen.getByTestId("wallet-balance").textContent).toBe("1250 FV");
    });
  });

  it("handles missing transaction kind safely", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/transactions")) {
          return new Response(
            JSON.stringify([{ id: 9, account_id: 7, amount: 50 }]),
            { status: 200, headers: { "Content-Type": "application/json" } },
          );
        }
        return new Response(
          JSON.stringify({ account_id: 7, balance: 550, currency: "FV" }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }),
    );

    render(<WalletPanel accountId={7} refreshToken={0} />);

    await waitFor(() => {
      expect(screen.getByTestId("wallet-balance").textContent).toBe("550 FV");
    });
    expect(screen.getByTestId("wallet-transactions").textContent).toContain("Transakcja");
  });
});
