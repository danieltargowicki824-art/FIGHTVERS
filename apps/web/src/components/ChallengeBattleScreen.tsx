import React, { useState } from "react";
import type { AcceptChallengeResponse, EngineVersion } from "../api/challenges";
import { ChallengeAcceptPanel } from "./ChallengeAcceptPanel";
import { FightReportView } from "./FightReportView";

interface ChallengeBattleScreenProps {
  challengeId: string;
  defaultEngine?: EngineVersion;
}

export const ChallengeBattleScreen: React.FC<ChallengeBattleScreenProps> = ({
  challengeId,
  defaultEngine,
}) => {
  const [response, setResponse] = useState<AcceptChallengeResponse | null>(null);
  const [lastRequestedEngine, setLastRequestedEngine] = useState<EngineVersion | undefined>(
    defaultEngine
  );

  function handleAccepted(nextResponse: AcceptChallengeResponse) {
    setResponse(nextResponse);
    const used = nextResponse.engine_version_used;
    if (used === "v1" || used === "v2") {
      setLastRequestedEngine((prev) => prev ?? used);
    }
  }

  return (
    <main className="challenge-battle-screen">
      <ChallengeAcceptPanel
        challengeId={challengeId}
        defaultEngine={defaultEngine}
        onAccepted={handleAccepted}
      />

      {response && (
        <FightReportView
          response={response}
          requestedEngine={lastRequestedEngine}
        />
      )}
    </main>
  );
};
