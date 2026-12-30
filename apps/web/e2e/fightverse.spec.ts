import { test, expect } from "@playwright/test";

test.describe("FIGHTVERSE v0.4/v0.5 smoke E2E", () => {
  test("przełącza główne zakładki i ładuje ranking", async ({ page }) => {
    await page.goto("/");

    await expect(page.getByRole("heading", { name: /FIGHTVERSE/i })).toBeVisible();
    await expect(page.getByRole("button", { name: "Historia" })).toBeVisible();

    await page.getByRole("button", { name: "Fizjologia" }).click();
    await expect(page.getByText(/Fizjologia i treningi/i)).toBeVisible();

    await page.getByRole("button", { name: "Sezony" }).click();
    await expect(page.getByText(/Sezony i tabela ligowa/i)).toBeVisible();

    await page.getByRole("button", { name: "Ranking" }).click();
    await expect(page.getByText(/Ranking zawodników/i)).toBeVisible();
  });
});
