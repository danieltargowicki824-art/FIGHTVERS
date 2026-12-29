import { afterEach, describe, expect, it, vi } from "vitest";
import { fetchChallengeHistory } from "../challenges";

describe("fetchChallengeHistory", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("returns parsed challenge history on 200 OK and forwards AbortSignal", async () => {
    const controller = new AbortController();
    const payload = [
      {
        challenge_id: "ch-1",
        status: "completed",
        engine_version_used: "v2",
      },
    ];

    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue(payload),
    });
    vi.stubGlobal("fetch", fetchMock);

    const result = await fetchChallengeHistory(controller.signal);

    expect(result).toEqual(payload);
    expect(fetchMock).toHaveBeenCalledWith("/api/challenges/history", {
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
