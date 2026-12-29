import { useState } from "react";
import {
  fetchChallengeHistory,
  type AcceptChallengeResponse,
  type EngineVersion,
} from "./api/challenges";
import { ChallengeAcceptPanel } from "./components/ChallengeAcceptPanel";
import { ChallengeBattleScreen } from "./components/ChallengeBattleScreen";
import { ChallengeHistorySection } from "./components/ChallengeHistorySection";
import { FightReportView } from "./components/FightReportView";

type ActiveTab = "history" | "battle" | "report";

export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("history");
  const [selectedChallengeId, setSelectedChallengeId] = useState<string | null>(null);
  const [requestedEngine, setRequestedEngine] = useState<EngineVersion>("auto");
  const [latestResponse, setLatestResponse] = useState<AcceptChallengeResponse | null>(null);

  const handleSelectChallenge = (challengeId: string) => {
    setSelectedChallengeId(challengeId);
    setActiveTab("battle");
  };

  const handleAccepted = (
    response: AcceptChallengeResponse,
    engine?: EngineVersion
  ) => {
    setLatestResponse(response);
    if (engine) {
      setRequestedEngine(engine);
    }
    setActiveTab("report");
  };

  return (
    <main className="fightverse-app">
      <header>
        <h1>FIGHTVERSE</h1>
        <nav aria-label="Widoki aplikacji">
          <button
            type="button"
            aria-pressed={activeTab === "history"}
            onClick={() => setActiveTab("history")}
          >
            Historia
          </button>
          <button
            type="button"
            aria-pressed={activeTab === "battle"}
            onClick={() => setActiveTab("battle")}
            disabled={!selectedChallengeId}
          >
            Walka
          </button>
          <button
            type="button"
            aria-pressed={activeTab === "report"}
            onClick={() => setActiveTab("report")}
            disabled={!latestResponse}
          >
            Raport
          </button>
        </nav>
        {selectedChallengeId && (
          <p role="status">Wybrane wyzwanie: {selectedChallengeId}</p>
        )}
      </header>

      {activeTab === "history" && (
        <ChallengeHistorySection
          loadHistory={fetchChallengeHistory}
          onSelectChallenge={handleSelectChallenge}
        />
      )}

      {activeTab === "battle" && selectedChallengeId && (
        <section className="challenge-workspace">
          <ChallengeAcceptPanel
            challengeId={selectedChallengeId}
            onAccepted={handleAccepted}
          />
          <ChallengeBattleScreen
            challengeId={selectedChallengeId}
            requestedEngine={requestedEngine}
            initialResponse={latestResponse ?? undefined}
          />
        </section>
      )}

      {activeTab === "report" && latestResponse && (
        <FightReportView
          response={latestResponse}
          requestedEngine={requestedEngine}
        />
      )}
    </main>
  );
}

export default App;
