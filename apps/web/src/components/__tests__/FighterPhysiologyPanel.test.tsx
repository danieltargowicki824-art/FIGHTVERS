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
      stamina_current: 85,
      stamina_max: 100,
      bonus_stamina_capacity: 0,
      fatigue: 15,
      conditioning: 80,
      level: 2,
      exp: 140,
      technical_skill: 50,
      strength_skill: 55,
      speed_skill: 52,
      endurance_skill: 54,
      mental_skill: 48,
    });
    const tickSpy = vi.spyOn(physiologyApi, "tickPhysiology").mockResolvedValue({
      fighter_id: 1,
      stamina_current: 90,
      stamina_max: 100,
      bonus_stamina_capacity: 0,
      fatigue: 10,
      conditioning: 82,
      level: 2,
      exp: 140,
      technical_skill: 50,
      strength_skill: 55,
      speed_skill: 52,
      endurance_skill: 54,
      mental_skill: 48,
    });

    render(<FighterPhysiologyPanel fighterId={1} />);

    expect(await screen.findAllByText("80")).toHaveLength(2);

    fireEvent.click(screen.getByRole("button", { name: "Tick czasu" }));

    await waitFor(() => expect(tickSpy).toHaveBeenCalledWith(1));
    expect(await screen.findAllByText("82")).toHaveLength(2);
  });
});



