import { expect, test } from "@playwright/test";

const LIVE = process.env.PLAYWRIGHT_LIVE_WALLET === "1";
const API_BASE = process.env.VITE_API_URL ?? "http://127.0.0.1:8000";
const ACCOUNT_ID = Number(process.env.E2E_WALLET_ACCOUNT_ID ?? "1");

test.describe("FIGHTVERSE live wallet E2E", () => {
  test.skip(!LIVE, "Set PLAYWRIGHT_LIVE_WALLET=1 with running API & DB to execute");

  test("reflects backend transaction in WalletPanel after refresh", async ({ page, request }) => {
    const delta = 100;
    const beforeRes = await request.get(`${API_BASE}/economy/wallets/${ACCOUNT_ID}`);
    expect(beforeRes.ok()).toBeTruthy();
    const before = (await beforeRes.json()) as { balance: number; currency?: string };

    const runId = Date.now();
    try {
      const txRes = await request.post(`${API_BASE}/economy/transactions`, {
        data: {
          account_id: ACCOUNT_ID,
          amount: delta,
          kind: "PURSE",
          tx_type: "PURSE",
          reference_key: `e2e-live-${runId}`,
        },
      });
      expect([200, 201]).toContain(txRes.status());

      await page.goto("/");
      const input = page.locator("#wallet-account-input");
      if (await input.count()) {
        await input.fill(String(ACCOUNT_ID));
      }

      const expected = `${before.balance + delta} ${before.currency ?? "FV"}`;
      await expect(page.getByTestId("wallet-balance")).toHaveText(expected, { timeout: 10_000 });
    } finally {
      try {
        await request.post(`${API_BASE}/economy/transactions`, {
          data: {
            account_id: ACCOUNT_ID,
            amount: -delta,
            kind: "PURSE",
            tx_type: "PURSE",
            reference_key: `e2e-live-revert-${runId}`,
          },
        });
      } catch {
        // Best-effort revert when backend rejects negative amounts
      }
    }
  });
});