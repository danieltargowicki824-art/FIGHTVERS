import { useState } from "react";
import { ChallengeHistorySection } from "./components/ChallengeHistorySection";
import { ChallengeAcceptPanel } from "./components/ChallengeAcceptPanel";
import { ChallengeBattleScreen } from "./components/ChallengeBattleScreen";
import { FightReportView } from "./components/FightReportView";
import { FighterPhysiologyPanel } from "./components/FighterPhysiologyPanel";
import type { Challenge } from "./api/challenges";

type Tab = "history" | "battle" | "report" | "physiology";

export function App() {
  const [tab, setTab] = useState<Tab>("history");
  const [selectedChallenge, setSelectedChallenge] = useState<Challenge | null>(null);
  const [lastFightId, setLastFightId] = useState<number | null>(null);

  const handleOpenChallenge = (challenge: Challenge) => {
    setSelectedChallenge(challenge);
    setTab("battle");
  };

  const handleAccepted = (fightId: number) => {
    setLastFightId(fightId);
    setTab("report");
  };

  return (
    <div className="fightverse-app">
      <header>
        <h1>FIGHTVERSE</h1>
        <nav aria-label="Nawigacja">
          <button
            type="button"
            aria-pressed={tab === "history"}
            onClick={() => setTab("history")}
          >
            Historia
          </button>
          <button
            type="button"
            aria-pressed={tab === "battle"}
            onClick={() => setTab("battle")}
          >
            Walka
          </button>
          <button
            type="button"
            aria-pressed={tab === "report"}
            onClick={() => setTab("report")}
          >
            Raport
          </button>
          <button
            type="button"
            aria-pressed={tab === "physiology"}
            onClick={() => setTab("physiology")}
          >
            Fizjologia
          </button>
        </nav>
      </header>

      <main>
        {tab === "history" && (
          <ChallengeHistorySection onOpenChallenge={handleOpenChallenge} />
        )}

        {tab === "battle" && (
          <div className="challenge-workspace">
            <ChallengeAcceptPanel
              challenge={selectedChallenge}
              onAccepted={handleAccepted}
            />
            <ChallengeBattleScreen challenge={selectedChallenge} />
          </div>
        )}

        {tab === "report" && <FightReportView fightId={lastFightId} />}

        {tab === "physiology" && <FighterPhysiologyPanel fighterId={1} />}
      </main>
    </div>
  );
}

export default App;
