import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as challengesApi from "../../api/challenges";
import { ChallengeCreatePanel } from "../ChallengeCreatePanel";

describe("ChallengeCreatePanel", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("submits snake_case payload and calls onCreated", async () => {
    const onCreated = vi.fn();
    const spy = vi.spyOn(challengesApi, "createChallenge").mockResolvedValue({
      id: 101,
      challenger_fighter_id: 1,
      challenged_fighter_id: 2,
      seed: 42,
      rounds: 3,
      status: "pending",
      fight_id: null,
      created_at: "2026-12-29T18:00:00Z",
    });

    render(<ChallengeCreatePanel onCreated={onCreated} />);

    fireEvent.click(screen.getByRole("button", { name: "Utwórz wyzwanie" }));

    await waitFor(() => {
      expect(spy).toHaveBeenCalledWith(
        {
          challenger_fighter_id: 1,
          challenged_fighter_id: 2,
          rounds: 3,
          seed: 42,
        },
        undefined
      );
      expect(onCreated).toHaveBeenCalledTimes(1);
    });
  });
});
