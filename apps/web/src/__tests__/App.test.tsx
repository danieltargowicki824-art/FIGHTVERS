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
      },
    ]);

    render(<App />);

    const openBtn = await screen.findByRole("button", { name: "Otwórz" });
    fireEvent.click(openBtn);

    expect(screen.getByRole("status").textContent).toContain("Wybrane wyzwanie: ch-77");
    expect(screen.getAllByText(/Akceptacja wyzwania/i).length).toBeGreaterThanOrEqual(1);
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
});
