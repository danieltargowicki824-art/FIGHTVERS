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
      {
        id: 3,
        account_id: 1,
        ring_name: "Nowak",
        gender: "MALE",
        weight_class: "M_LW",
        stance: "ORTHODOX",
        wins: 7,
        losses: 2,
        draws: 0,
      },
    ]);

    render(<FighterLeaderboardPanel />);

    expect(await screen.findByText("Nowak")).toBeTruthy();
    expect(screen.getByText("M_LW")).toBeTruthy();
  });
});
