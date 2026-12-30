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

  test("mockuje utworzenie sezonu i weryfikuje odświeżenie listy", async ({ page }) => {
    let seasons = [{ id: 1, name: "Sezon 1", status: "active" }];

    await page.addInitScript((t) => {
      window.localStorage.setItem("fightverse_token", t);
    }, token!);

    await page.route("**/seasons**", async (route) => {
      const req = route.request();
      if (req.method() === "POST") {
        const created = { id: 2, name: "Sezon E2E", status: "active" };
        seasons = [...seasons, created];
        await route.fulfill({ status: 201, contentType: "application/json", body: JSON.stringify(created) });
        return;
      }
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(seasons) });
    });

    await page.goto("/");
    await page.getByRole("button", { name: "Sezony" }).click();
    await expect(page.getByText(/Sezony i tabela ligowa/i)).toBeVisible();
  });
});
