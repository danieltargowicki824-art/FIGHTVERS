import { cleanup, fireEvent, render, screen } from "@testing-library/react";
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
});
