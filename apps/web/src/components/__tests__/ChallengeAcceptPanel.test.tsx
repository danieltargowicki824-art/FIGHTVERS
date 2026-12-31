import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as challengesApi from "../../api/challenges";
import { ChallengeAcceptPanel } from "../ChallengeAcceptPanel";

describe("ChallengeAcceptPanel", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it("sends selected engine_version and passes requestedEngine to onAccepted", async () => {
    const onAccepted = vi.fn();
    const spy = vi.spyOn(challengesApi, "acceptChallenge").mockResolvedValue({
      challenge_id: "ch-42",
      status: "completed",
      engine_version_used: "v2",
      report: {
        engine_version: "v2",
        winner_id: "fighter-a",
      },
    });

    render(<ChallengeAcceptPanel challengeId="ch-42" onAccepted={onAccepted} />);

    expect(screen.getByLabelText(/Auto \(domyślny wybór backendu\)/i)).toBeTruthy();
    fireEvent.click(screen.getByLabelText(/v2 — fizjologia/i));
    fireEvent.click(screen.getByRole("button", { name: /Akceptuj i symuluj/i }));

    await waitFor(() => {
      expect(spy).toHaveBeenCalledWith("ch-42", { engine_version: "v2" });
      expect(onAccepted).toHaveBeenCalledTimes(1);
    });

    expect(onAccepted.mock.calls[0][1]).toBe("v2");
  });

  it("disables submit button while simulation is in flight", async () => {
    let resolveAccept!: (value: Awaited<ReturnType<typeof challengesApi.acceptChallenge>>) => void;
    const pending = new Promise<Awaited<ReturnType<typeof challengesApi.acceptChallenge>>>((resolve) => {
      resolveAccept = resolve;
    });

    vi.spyOn(challengesApi, "acceptChallenge").mockReturnValue(pending);

    render(<ChallengeAcceptPanel challengeId="ch-pending" />);

    const button = screen.getByRole("button", { name: /Akceptuj i symuluj/i }) as HTMLButtonElement;
    fireEvent.click(button);

    await waitFor(() => {
      expect(button.disabled).toBe(true);
    });

    resolveAccept({
      challenge_id: "ch-pending",
      status: "completed",
      engine_version_used: "v2",
      report: { engine_version: "v2", winner_id: "fighter-a" },
    });

    await waitFor(() => {
      expect(button.disabled).toBe(false);
    });
  });

  it("renders alert on API failure", async () => {
    vi.spyOn(challengesApi, "acceptChallenge").mockRejectedValue(
      new Error("503 Engine unavailable")
    );

    render(<ChallengeAcceptPanel challengeId="ch-err" />);

    fireEvent.click(screen.getByRole("button", { name: /Akceptuj i symuluj/i }));

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("503 Engine unavailable");
  });

  it("renders entry fee info when provided", () => {
    render(<ChallengeAcceptPanel challengeId="ch-fee" entryFee={200} />);
    expect(screen.getByText(/Wpisowe:\s*200\s*FV/i)).toBeTruthy();
  });
});