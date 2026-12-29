import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as seasonsApi from "../../api/seasons";
import { SeasonsStandingsPanel } from "../SeasonsStandingsPanel";

describe("SeasonsStandingsPanel", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("loads seasons and renders standings rows", async () => {
    vi.spyOn(seasonsApi, "fetchSeasons").mockResolvedValue([
      { id: 1, name: "Sezon 1", status: "ACTIVE" },
    ]);
    vi.spyOn(seasonsApi, "fetchSeasonStandings").mockResolvedValue([
      { fighter_id: 7, fighter_name: "Kowalski", points: 12, wins: 4, losses: 1, rank: 1 },
    ]);

    render(<SeasonsStandingsPanel />);

    expect(await screen.findByText("Kowalski")).toBeTruthy();
    expect(screen.getByText("12")).toBeTruthy();
  });
});
