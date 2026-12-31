import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as challengesApi from "../api/challenges";
import { App } from "../App";

describe("App", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("opens selected challenge from history into battle view", async () => {
    vi.spyOn(challengesApi, "fetchChallengeHistory").mockResolvedValue([
      {
        challenge_id: "ch-77",
        status: "completed",
        engine_version_used: "v2",
        entry_fee: 150,
      },
    ]);

    render(<App />);

    const openBtn = await screen.findByRole("button", { name: "Otwórz" });
    fireEvent.click(openBtn);

    expect(screen.getByRole("status").textContent).toContain("Wybrane wyzwanie: ch-77");
    expect(screen.getAllByText(/Akceptacja wyzwania/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Wpisowe:\s*150\s*FV/i)).toBeTruthy();
  });

  it("refreshes challenge history after creating a new challenge", async () => {
    const historySpy = vi
      .spyOn(challengesApi, "fetchChallengeHistory")
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce([
        {
          challenge_id: "105",
          status: "pending",
          engine_version_used: "v1",
        },
      ]);

    const createSpy = vi
      .spyOn(challengesApi, "createChallenge")
      .mockResolvedValue({
        id: 105,
        challenger_fighter_id: 1,
        challenged_fighter_id: 2,
        seed: 42,
        rounds: 3,
        status: "pending",
        fight_id: null,
        created_at: "2026-12-29T18:13:00Z",
      });

    render(<App />);

    await waitFor(() => expect(historySpy).toHaveBeenCalledTimes(1));

    fireEvent.click(screen.getByRole("button", { name: "Utwórz wyzwanie" }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledTimes(1);
      expect(historySpy).toHaveBeenCalledTimes(2);
    });
  });

  it("refreshes history/wallet state after accepting a challenge in battle screen", async () => {
    const historySpy = vi
      .spyOn(challengesApi, "fetchChallengeHistory")
      .mockResolvedValue([
        {
          challenge_id: "ch-88",
          status: "pending",
          engine_version_used: "v2",
        },
      ]);

    const acceptSpy = vi
      .spyOn(challengesApi, "acceptChallenge")
      .mockResolvedValue({
        challenge_id: "ch-88",
        status: "completed",
        engine_version_used: "v2",
        report: {
          engine_version: "v2",
          winner_id: "fighter-a",
          summary_log: ["Settled"],
        },
      });

    render(<App />);

    const openBtn = await screen.findByRole("button", { name: "Otwórz" });
    fireEvent.click(openBtn);

    const acceptBtn = screen.getByRole("button", { name: /Akceptuj i symuluj/i });
    fireEvent.click(acceptBtn);

    await waitFor(() => {
      expect(acceptSpy).toHaveBeenCalledTimes(1);
    });

    fireEvent.click(screen.getByRole("button", { name: "Historia" }));

    await waitFor(() => {
      expect(historySpy).toHaveBeenCalledTimes(2);
    });
  });

  it("refreshes wallet balance after accepting a challenge in battle screen", async () => {
    vi.spyOn(challengesApi, "fetchChallengeHistory").mockResolvedValue([
      {
        challenge_id: "ch-99",
        status: "pending",
        engine_version_used: "v2",
        entry_fee: 100,
      },
    ]);

    vi.spyOn(challengesApi, "acceptChallenge").mockResolvedValue({
      challenge_id: "ch-99",
      status: "completed",
      engine_version_used: "v2",
      report: {
        engine_version: "v2",
        winner_id: "fighter-a",
        summary_log: ["Settled with fee"],
      },
    });

    let walletCalls = 0;
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/economy/wallets/1/transactions")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url.includes("/economy/wallets/1")) {
        walletCalls += 1;
        const balance = walletCalls === 1 ? 500 : 600;
        return new Response(JSON.stringify({ account_id: 1, balance, currency: "FV" }), {
          status: 200,
        });
      }
      if (url.includes("/economy/shop")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      return new Response("{}", { status: 200 });
    });

    vi.stubGlobal("fetch", fetchMock);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId("wallet-balance").textContent).toContain("500 FV");
    });

    const openBtn = await screen.findByRole("button", { name: /Otw?rz/i });
    fireEvent.click(openBtn);

    const acceptBtn = screen.getByRole("button", { name: /Akceptuj i symuluj/i });
    fireEvent.click(acceptBtn);

    await waitFor(() => {
      expect(screen.getByTestId("wallet-balance").textContent).toContain("600 FV");
    });

    vi.unstubAllGlobals();
  });
});
