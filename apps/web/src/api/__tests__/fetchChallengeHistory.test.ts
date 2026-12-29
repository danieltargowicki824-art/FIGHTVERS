import { afterEach, describe, expect, it, vi } from "vitest";
import { fetchChallengeHistory } from "../challenges";

describe("fetchChallengeHistory", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("maps /api/challenges items to challenge_id and forwards AbortSignal", async () => {
    const controller = new AbortController();
    const payload = [
      {
        id: 1,
        challenger_fighter_id: 2,
        challenged_fighter_id: 3,
        seed: 42,
        rounds: 3,
        status: "completed",
        fight_id: 9,
        created_at: "2026-12-29T17:00:00Z",
      },
    ];

    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue(payload),
    });
    vi.stubGlobal("fetch", fetchMock);

    const result = await fetchChallengeHistory(controller.signal);

    expect(result[0].challenge_id).toBe("1");
    expect(result[0].status).toBe("completed");
    expect(fetchMock).toHaveBeenCalledWith("/api/challenges", {
      signal: controller.signal,
    });
  });

  it("throws formatted error on non-OK response", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 502,
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(fetchChallengeHistory()).rejects.toThrow(
      "Błąd pobierania historii (502)"
    );
  });
});
