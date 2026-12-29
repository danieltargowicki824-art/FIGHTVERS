import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ChallengeHistorySection } from "../ChallengeHistorySection";

describe("ChallengeHistorySection", () => {
  afterEach(() => {
    cleanup();
  });

  it("shows loading state and renders items after fetch", async () => {
    const loadHistory = vi.fn().mockResolvedValue([
      {
        challenge_id: "ch-10",
        status: "completed",
        requested_engine: "v2",
        engine_version_used: "v2",
        winner_id: "fighter-a",
      },
    ]);

    render(<ChallengeHistorySection loadHistory={loadHistory} />);
    expect(screen.getByRole("status").textContent).toContain("Ładowanie historii wyzwań");

    await waitFor(() => {
      expect(screen.getByText("ch-10")).toBeTruthy();
    });
  });

  it("renders alert on fetch failure", async () => {
    const loadHistory = vi.fn().mockRejectedValue(new Error("502 Bad Gateway"));

    render(<ChallengeHistorySection loadHistory={loadHistory} />);

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("502 Bad Gateway");
  });

  it("forwards selected challenge id", async () => {
    const onSelect = vi.fn();
    const loadHistory = vi.fn().mockResolvedValue([
      {
        challenge_id: "ch-22",
        status: "completed",
        engine_version_used: "v1",
      },
    ]);

    render(
      <ChallengeHistorySection
        loadHistory={loadHistory}
        onSelectChallenge={onSelect}
      />
    );

    const openBtn = await screen.findByRole("button", { name: "Otwórz" });
    fireEvent.click(openBtn);
    expect(onSelect).toHaveBeenCalledWith("ch-22");
  });
});
