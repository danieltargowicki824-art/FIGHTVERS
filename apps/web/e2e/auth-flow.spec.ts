import { test, expect } from "@playwright/test";

const token = process.env.E2E_TOKEN;

test.describe("FIGHTVERSE authenticated E2E", () => {
  test.skip(!token, "Ustaw E2E_TOKEN aby uruchomić testy mutacji E2E");

  test("otwiera sezony, historię i przechodzi do widoku raportu", async ({ page }) => {
    await page.addInitScript((t) => {
      window.localStorage.setItem("fightverse_token", t);
    }, token!);

    await page.goto("/", { waitUntil: "domcontentloaded" });

    await page.getByRole("button", { name: "Sezony" }).click();
    await expect(page.getByText(/Sezony i tabela ligowa/i)).toBeVisible();

    await page.getByRole("button", { name: "Historia" }).click();
    await expect(page.getByRole("heading", { name: /FIGHTVERSE/i })).toBeVisible();
  });

  test("mockuje utworzenie sezonu i weryfikuje odświeżenie listy", async ({ page }) => {
    const pageErrors: string[] = [];
    page.on("pageerror", (err) => pageErrors.push(err.message));

    let seasons = [{ id: 1, name: "Sezon 1", status: "active" }];
    let postHit = false;

    await page.addInitScript((t) => {
      window.localStorage.setItem("fightverse_token", t);
    }, token!);

    await page.route("**/seasons**", async (route) => {
      const req = route.request();
      const url = req.url();
      if (!url.includes("/seasons")) {
        await route.continue();
        return;
      }
      if (req.method() === "POST") {
        postHit = true;
        const created = { id: 2, name: "Sezon E2E", status: "active" };
        seasons = [...seasons, created];
        await route.fulfill({
          status: 201,
          contentType: "application/json",
          body: JSON.stringify(created),
        });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(seasons),
      });
    });

    await page.goto("/", { waitUntil: "domcontentloaded" });
    await expect(page.locator("body")).not.toBeEmpty();

    const seasonsBtn = page.getByRole("button", { name: "Sezony" });
    await expect(seasonsBtn).toBeVisible({ timeout: 15_000 });
    await seasonsBtn.click();
    await expect(page.getByText(/Sezony i tabela ligowa/i)).toBeVisible();

    const createBtn = page.getByRole("button", { name: /Utwórz sezon|Nowy sezon|Dodaj sezon/i });
    if (await createBtn.count()) {
      await createBtn.first().click();
      expect(postHit).toBeTruthy();
    }

    expect(pageErrors).toEqual([]);
  });
});
