import React, { useState } from "react";
import { acceptChallenge, type AcceptChallengeResponse, type EngineVersion } from "../api/challenges";

interface ChallengeAcceptPanelProps {
  challengeId: string;
  entryFee?: number;
  defaultEngine?: EngineVersion;
  onAccepted?: (response: AcceptChallengeResponse, requestedEngine?: EngineVersion) => void;
}

export const ChallengeAcceptPanel: React.FC<ChallengeAcceptPanelProps> = ({
  challengeId,
  entryFee,
  defaultEngine,
  onAccepted,
}) => {
  const [selectedEngine, setSelectedEngine] = useState<EngineVersion | "auto">(
    defaultEngine ?? "auto"
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleAccept() {
    setLoading(true);
    setError(null);
    const engineVersion = selectedEngine === "auto" ? undefined : selectedEngine;
    try {
      const response = await acceptChallenge(challengeId, { engine_version: engineVersion });
      onAccepted?.(response, engineVersion);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nie udało się zaakceptować wyzwania.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="challenge-accept-panel" data-engine-selected={selectedEngine}>
      {(entryFee ?? 0) > 0 && <p className="entry-fee-info">Wpisowe: {entryFee} FV</p>}
      <h3>Akceptacja wyzwania</h3>

      <fieldset disabled={loading}>
        <legend>Silnik symulacji (bez wpływu na uczciwość RPG)</legend>

        <label>
          <input
            type="radio"
            name={`engine-${challengeId}`}
            checked={selectedEngine === "auto"}
            onChange={() => setSelectedEngine("auto")}
          />
          Auto (domyślny wybór backendu)
        </label>

        <label>
          <input
            type="radio"
            name={`engine-${challengeId}`}
            checked={selectedEngine === "v2"}
            onChange={() => setSelectedEngine("v2")}
          />
          v2 — fizjologia i mapowanie kontuzji
        </label>

        <label>
          <input
            type="radio"
            name={`engine-${challengeId}`}
            checked={selectedEngine === "v1"}
            onChange={() => setSelectedEngine("v1")}
          />
          v1 — klasyczny / szybki podgląd
        </label>
      </fieldset>

      {error && <p role="alert">{error}</p>}

      <button type="button" onClick={handleAccept} disabled={loading}>
        {loading ? "Symulowanie..." : "Akceptuj i symuluj"}
      </button>
    </section>
  );
};