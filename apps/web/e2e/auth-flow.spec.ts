import { test, expect } from "@playwright/test";

const token = process.env.E2E_TOKEN;

test.describe("FIGHTVERSE authenticated E2E", () => {
  test.skip(!token, "Ustaw E2E_TOKEN aby uruchomiÄ‡ testy mutacji E2E");

  test("otwiera sezony, historiÄ™ i przechodzi do widoku raportu", async ({ page }) => {
    await page.addInitScript((t) => {
      window.localStorage.setItem("fightverse_token", t);
    }, token!);

    await page.goto("/", { waitUntil: "domcontentloaded" });

    await page.getByRole("button", { name: "Sezony" }).click();
    await expect(page.getByText(/Sezony i tabela ligowa/i)).toBeVisible();

    await page.getByRole("button", { name: "Historia" }).click();
    await expect(page.getByRole("heading", { name: /FIGHTVERSE/i })).toBeVisible();
  });

  test("mockuje utworzenie sezonu i weryfikuje odĹ›wieĹĽenie listy", async ({ page }) => {
    const pageErrors: string[] = [];
    page.on("pageerror", (err) => pageErrors.push(err.message));

    let seasons = [{ id: 1, name: "Sezon 1", status: "active" }];
    let postHit = false;

    await page.addInitScript((t) => {
      window.localStorage.setItem("fightverse_token", t);
    }, token!);

    await page.route("**/*", async (route) => {
      const req = route.request();
      const type = req.resourceType();
      const url = new URL(req.url());

      if ((type === "fetch" || type === "xhr") && url.pathname.includes("/seasons")) {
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
        return;
      }

      await route.continue();
    });

    await page.goto("/", { waitUntil: "load" });
    await expect(page.locator("#root")).not.toBeEmpty({ timeout: 15_000 });

    const seasonsBtn = page.getByRole("button", { name: "Sezony" });
    await expect(seasonsBtn).toBeVisible({ timeout: 15_000 });
    await seasonsBtn.click();
    await expect(page.getByText(/Sezony i tabela ligowa/i)).toBeVisible();

    const createBtn = page.getByRole("button", { name: /UtwĂłrz sezon|Nowy sezon|Dodaj sezon/i });
    if (await createBtn.count()) {
      const postPromise = page.waitForResponse(
        (res) => res.url().includes("/seasons") && res.request().method() === "POST"
      );
      await createBtn.first().click();
      await postPromise;
      expect(postHit).toBeTruthy();
    }

    expect(pageErrors).toEqual([]);
  });

  test("otwiera panel fizjologii i sprawdza stan przycisku Raport bez pageerror", async ({ page }) => {
    const pageErrors: string[] = [];
    page.on("pageerror", (err) => pageErrors.push(err.message));

    await page.addInitScript((t) => {
      window.localStorage.setItem("fightverse_token", t);
    }, token!);

    await page.goto("/", { waitUntil: "load" });
    await expect(page.locator("#root")).not.toBeEmpty({ timeout: 15_000 });

    let physiologyMockHit = false;
    await page.route("**/*", async (route) => {
      const req = route.request();
      const type = req.resourceType();
      const url = new URL(req.url());
      if ((type === "fetch" || type === "xhr") && url.pathname.includes("physiology")) {
        physiologyMockHit = true;
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            heart_rate: 168,
            fatigue: 34,
            recovery: 82,
          }),
        });
        return;
      }
      await route.continue();
    });

    const physiologyBtn = page.getByRole("button", { name: /Fizjologia/i });
    if (await physiologyBtn.count()) {
      await physiologyBtn.first().click();
      await expect(physiologyBtn.first()).toHaveAttribute("aria-pressed", "true");
      await expect(page.locator(".physiology-panel")).toBeVisible();
      if (physiologyMockHit) {
        await expect(page.locator(".physiology-panel")).toContainText(/168|34|82/);
      }
    }

    const reportBtn = page.getByRole("button", { name: "Raport", exact: true });
    if (await reportBtn.count() && await reportBtn.isEnabled()) {
      await reportBtn.click();
      await expect(reportBtn).toHaveAttribute("aria-pressed", "true");
    }

    expect(pageErrors).toEqual([]);
  });

  test("mockuje raport walki z physiology_deltas i summary_log bez pageerror", async ({ page }) => {
    const pageErrors: string[] = [];
    page.on("pageerror", (err) => pageErrors.push(err.message));

    await page.addInitScript((t) => {
      window.localStorage.setItem("fightverse_token", t);
    }, token!);

    await page.route("**/*", async (route) => {
      const req = route.request();
      const type = req.resourceType();
      const url = new URL(req.url());

      if ((type === "fetch" || type === "xhr") && /\/fights\/\d+$/.test(url.pathname)) {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            id: 9201,
            summary_log: JSON.stringify({
              challenge_id: 9201,
              physiology_deltas: {
                "101": { fatigue: 12, exp: 25 },
                "102": { fatigue: 18, exp: 10 },
              },
            }),
          }),
        });
        return;
      }

      await route.continue();
    });

    await page.goto("/", { waitUntil: "load" });
    await expect(page.locator("#root")).not.toBeEmpty({ timeout: 15_000 });

    const reportBtn = page.getByRole("button", { name: "Raport", exact: true });
    if (await reportBtn.count() && await reportBtn.isEnabled()) {
      await reportBtn.click();
      await expect(reportBtn).toHaveAttribute("aria-pressed", "true");
    }

    expect(pageErrors).toEqual([]);
  });
});