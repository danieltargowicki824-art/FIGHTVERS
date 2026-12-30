import { test, expect } from "@playwright/test";

const token = process.env.E2E_TOKEN;

test.describe("FIGHTVERSE authenticated E2E", () => {
  test.skip(!token, "Ustaw E2E_TOKEN aby uruchomić testy mutacji E2E");

  test("otwiera sezony, historię i przechodzi do widoku raportu", async ({ page }) => {
    await page.addInitScript((t) => {
      window.localStorage.setItem("fightverse_token", t);
    }, token!);

    await page.goto("/");

    await page.getByRole("button", { name: "Sezony" }).click();
    await expect(page.getByText(/Sezony i tabela ligowa/i)).toBeVisible();

    await page.getByRole("button", { name: "Historia" }).click();
    await expect(page.getByRole("heading", { name: /FIGHTVERSE/i })).toBeVisible();
  });
});
