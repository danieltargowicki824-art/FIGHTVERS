import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as leaderboardApi from "../../api/leaderboard";
import { FighterLeaderboardPanel } from "../FighterLeaderboardPanel";

describe("FighterLeaderboardPanel", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("renders leaderboard rows", async () => {
    vi.spyOn(leaderboardApi, "fetchLeaderboard").mockResolvedValue([
      { fighter_id: 3, fighter_name: "Nowak", rating: 1420, wins: 7, losses: 2, rank: 1 },
    ]);

    render(<FighterLeaderboardPanel />);

    expect(await screen.findByText("Nowak")).toBeTruthy();
    expect(screen.getByText("1420")).toBeTruthy();
  });
});
