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

  function handleAccepted(
    nextResponse: AcceptChallengeResponse,
    requestedEngine?: EngineVersion
  ) {
    setResponse(nextResponse);
    setLastRequestedEngine(requestedEngine);
  }

  return (
    <main className="challenge-battle-screen">
      <ChallengeAcceptPanel
        challengeId={challengeId}
        defaultEngine={defaultEngine}
        onAccepted={(res, reqEngine) => handleAccepted(res, reqEngine)}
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
