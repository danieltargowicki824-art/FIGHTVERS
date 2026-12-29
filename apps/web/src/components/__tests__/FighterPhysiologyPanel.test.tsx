import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as physiologyApi from "../../api/physiology";
import { FighterPhysiologyPanel } from "../FighterPhysiologyPanel";

describe("FighterPhysiologyPanel", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("loads physiology state and triggers tick", async () => {
    vi.spyOn(physiologyApi, "fetchPhysiology").mockResolvedValue({
      fighter_id: 1,
      stamina: 85,
      fatigue: 15,
      status: "READY",
    });
    const tickSpy = vi.spyOn(physiologyApi, "tickPhysiology").mockResolvedValue({
      fighter_id: 1,
      stamina: 90,
      fatigue: 10,
      status: "READY",
    });

    render(<FighterPhysiologyPanel fighterId={1} />);

    expect(await screen.findByText("85")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Tick czasu" }));

    await waitFor(() => expect(tickSpy).toHaveBeenCalledWith(1));
    expect(await screen.findByText("90")).toBeTruthy();
  });
});

