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
      {
        id: 1,
        name: "Sezon 1",
        weight_class: "M_LW",
        status: "ACTIVE",
        created_at: "2026-01-01T00:00:00Z",
      },
    ]);
    vi.spyOn(seasonsApi, "fetchSeasonStandings").mockResolvedValue([
      {
        id: 10,
        season_id: 1,
        fighter_id: 7,
        points: 12,
        wins: 4,
        draws: 0,
        losses: 1,
        joined_at: "2026-01-01T00:00:00Z",
      },
    ]);

    render(<SeasonsStandingsPanel />);

    expect(await screen.findByText("Zawodnik #7")).toBeTruthy();
    expect(screen.getByText("12")).toBeTruthy();
  });
});
