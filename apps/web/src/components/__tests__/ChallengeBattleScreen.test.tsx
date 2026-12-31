import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as challengesApi from "../../api/challenges";
import { ChallengeBattleScreen } from "../ChallengeBattleScreen";

describe("ChallengeBattleScreen", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it("updates requestedEngine on subsequent accepts and surfaces fallback badge", async () => {
    const spy = vi
      .spyOn(challengesApi, "acceptChallenge")
      .mockResolvedValueOnce({
        challenge_id: "ch-1",
        status: "completed",
        engine_version_used: "v1",
        report: {
          engine_version: "v1",
          winner_id: "fighter-a",
          summary_log: ["Legacy KO"],
        },
      })
      .mockResolvedValueOnce({
        challenge_id: "ch-1",
        status: "completed",
        engine_version_used: "v2",
        report: {
          engine_version: "v2",
          winner_id: "fighter-b",
          physiology_deltas: [{ fighterId: "fighter-b", staminaDelta: -8, injuries: [] }],
        },
      });

    render(<ChallengeBattleScreen challengeId="ch-1" />);

    fireEvent.click(screen.getByLabelText(/v2 — fizjologia/i));
    fireEvent.click(screen.getByRole("button", { name: /Akceptuj i symuluj/i }));

    const statusBadge = await screen.findByRole("status");
    expect(statusBadge.textContent).toContain("fallback z v2");

    fireEvent.click(screen.getByLabelText(/v2 — fizjologia/i));
    fireEvent.click(screen.getByRole("button", { name: /Akceptuj i symuluj/i }));

    await waitFor(() => {
      expect(spy).toHaveBeenCalledTimes(2);
      expect(screen.queryByRole("status")).toBeNull();
    });

    expect(screen.getByText(/Silnik: v2/i)).toBeTruthy();
  });

  it("calls onSettled and displays entryFee", async () => {
    const onSettled = vi.fn();
    vi.spyOn(challengesApi, "acceptChallenge").mockResolvedValueOnce({
      challenge_id: "ch-2",
      status: "completed",
      engine_version_used: "v2",
      report: {
        engine_version: "v2",
        winner_id: "fighter-a",
        summary_log: ["Clean win"],
      },
    });

    render(
      <ChallengeBattleScreen
        challengeId="ch-2"
        entryFee={150}
        onSettled={onSettled}
      />,
    );

    expect(screen.getByText(/Wpisowe: 150 FV/i)).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: /Akceptuj i symuluj/i }));

    await waitFor(() => {
      expect(onSettled).toHaveBeenCalledTimes(1);
    });
  });
});
