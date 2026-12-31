import React, { useState } from "react";
import type { AcceptChallengeResponse, EngineVersion } from "../api/challenges";
import { ChallengeAcceptPanel } from "./ChallengeAcceptPanel";
import { FightReportView } from "./FightReportView";

interface ChallengeBattleScreenProps {
  challengeId: string;
  entryFee?: number;
  defaultEngine?: EngineVersion;
  onSettled?: () => void;
}

export const ChallengeBattleScreen: React.FC<ChallengeBattleScreenProps> = ({
  challengeId,
  entryFee,
  defaultEngine,
  onSettled,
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
    onSettled?.();
  }

  return (
    <main className="challenge-battle-screen">
      <ChallengeAcceptPanel
        challengeId={challengeId}
        entryFee={entryFee}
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