import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { FightReportView } from "../FightReportView";

describe("FightReportView", () => {
  afterEach(() => cleanup());
  it("renders v2 physiology_deltas and round_scores", () => {
    render(
      <FightReportView
        requestedEngine="v2"
        response={{
          challenge_id: "ch-1",
          status: "completed",
          engine_version_used: "v2",
          report: {
            engine_version: "v2",
            winner_id: "fighter-a",
            round_scores: [{ round: 1, a: 10, b: 9 }],
            physiology_deltas: [
              { fighterId: "fighter-a", staminaDelta: -12, injuries: ["bruised_rib"] },
            ],
            events: [{ round: 1, type: "strike", summary: "Clean body kick" }],
          },
        }}
      />
    );

    expect(screen.getByText(/Silnik: v2/i)).toBeTruthy();
    expect(screen.getAllByText(/fighter-a/i)).toHaveLength(2);
    expect(screen.getByText(/bruised_rib/i)).toBeTruthy();
    expect(screen.getByText(/Clean body kick/i)).toBeTruthy();
  });

  it("falls back cleanly for legacy v1 without physiology_deltas", () => {
    render(
      <FightReportView
        requestedEngine="v2"
        response={{
          challenge_id: "ch-legacy",
          status: "completed",
          engine_version_used: "v1",
          report: {
            winner_id: "fighter-b",
            summary_log: ["Legacy KO in round 2"],
          },
        }}
      />
    );

    expect(screen.getByRole("status").textContent).toContain("fallback z v2");
    expect(screen.getByText(/Brak danych fizjologii dla tego wpisu/i)).toBeTruthy();
    expect(screen.getByText(/Legacy KO in round 2/i)).toBeTruthy();
  });

  it("renders fatigueDelta and stats entries when present", () => {
    render(
      <FightReportView
        response={{
          challenge_id: "ch-stats",
          status: "completed",
          engine_version_used: "v2",
          report: {
            engine_version: "v2",
            winner_id: "fighter-b",
            stats: { strikes_landed: 42, accuracy: "64%" },
            physiology_deltas: [
              { fighterId: "fighter-b", staminaDelta: -5, fatigueDelta: 18 },
            ],
          },
        }}
      />
    );

    expect(screen.getByTestId("engine-badge").getAttribute("data-engine")).toBe("v2");
    expect(screen.getByText(/strikes_landed: 42/i)).toBeTruthy();
    expect(screen.getByText(/zmęczenie: 18/i)).toBeTruthy();
  });

  it("formats object injuries, fighter_a/fighter_b scores, and event description fallback", () => {
    render(
      <FightReportView
        response={{
          challenge_id: "ch-v2-extra",
          status: "completed",
          engine_version_used: "v2",
          report: {
            engine_version: "v2",
            winner_id: "fighter-a",
            round_scores: [{ fighter_a: 10, fighter_b: 8 }],
            physiology_deltas: [
              {
                fighterId: "fighter-a",
                injuries: [{ code: "cut_brow", severity: 1 }],
              },
            ],
            events: [{ type: "clinch", description: "Control against cage" }],
          },
        }}
      />
    );

    expect(screen.getByText("10")).toBeTruthy();
    expect(screen.getByText("8")).toBeTruthy();
    expect(screen.getByText(/cut_brow/)).toBeTruthy();
    expect(screen.getByText(/Control against cage/)).toBeTruthy();
  });

  it("renders round_scores table rows and total rounds", () => {
    render(
      <FightReportView
        response={{
          challenge_id: "ch-rounds",
          status: "completed",
          engine_version_used: "v2",
          report: {
            engine_version: "v2",
            winner_id: "fighter-a",
            round_scores: [
              { round: 1, a: 10, b: 9 },
              { round: 2, a: 9, b: 10 },
            ],
          },
        }}
      />
    );

    expect(screen.getByText("1")).toBeTruthy();
    expect(screen.getByText("2")).toBeTruthy();
    expect(screen.getAllByText("9").length).toBeGreaterThanOrEqual(2);
  });
});
