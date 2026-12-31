import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ChallengeHistoryList, type ChallengeHistoryItem } from "../ChallengeHistoryList";

const SAMPLE_ITEMS: ChallengeHistoryItem[] = [
  {
    challenge_id: "ch-1",
    status: "completed",
    requested_engine: "v2",
    engine_version_used: "v2",
    winner_id: "fighter-a",
  },
  {
    challenge_id: "ch-2",
    status: "completed",
    requested_engine: "v2",
    engine_version_used: "v1",
    fallback_from: "v2",
    winner_id: "fighter-b",
  },
  {
    challenge_id: "ch-3",
    status: "completed",
    requested_engine: "auto",
    engine_version_used: "v1",
    winner_id: "fighter-a",
  },
];

describe("ChallengeHistoryList", () => {
  afterEach(() => {
    cleanup();
  });

  it("filters challenges by engine and shows fallback badge", () => {
    const onSelect = vi.fn();
    render(<ChallengeHistoryList items={SAMPLE_ITEMS} onSelectChallenge={onSelect} />);

    expect(screen.getByText("ch-1")).toBeTruthy();
    expect(screen.getByText("ch-2")).toBeTruthy();
    expect(screen.getByText("ch-3")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toContain("fallback z v2");

    fireEvent.click(screen.getByRole("button", { name: "v2" }));
    expect(screen.getByText("ch-1")).toBeTruthy();
    expect(screen.queryByText("ch-2")).toBeNull();
    expect(screen.queryByText("ch-3")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "auto" }));
    expect(screen.getByText("ch-3")).toBeTruthy();
    expect(screen.queryByText("ch-1")).toBeNull();

    fireEvent.click(screen.getAllByRole("button", { name: "Otwórz" })[0]);
    expect(onSelect).toHaveBeenCalledWith("ch-3");
  });
  it("renders entry_fee badge when greater than zero", () => {
    render(
      <ChallengeHistoryList
        items={[
          {
            challenge_id: "ch-fee",
            status: "PENDING",
            engine_version_used: "v1",
            entry_fee: 150,
          },
        ]}
      />
    );
    expect(screen.getByText(/Wpisowe:\s*150\s*FV/i)).toBeTruthy();
  });
});
