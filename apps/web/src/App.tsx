import { useCallback, useState } from "react";
import {
  fetchChallengeHistory,
  type AcceptChallengeResponse,
  type EngineVersion,
} from "./api/challenges";
import { ChallengeBattleScreen } from "./components/ChallengeBattleScreen";
import { ChallengeCreatePanel } from "./components/ChallengeCreatePanel";
import { ChallengeHistorySection } from "./components/ChallengeHistorySection";
import type { ChallengeHistoryItem } from "./components/ChallengeHistoryList";
import { FightReportView } from "./components/FightReportView";
import { AuthSessionBar } from "./components/AuthSessionBar";
import { FighterPhysiologyPanel } from "./components/FighterPhysiologyPanel";
import { SeasonsStandingsPanel } from "./components/SeasonsStandingsPanel";
import { FighterLeaderboardPanel } from "./components/FighterLeaderboardPanel";
import { WalletPanel } from "./components/WalletPanel";
import { ShopPanel } from "./components/ShopPanel";

type ActiveTab =
  | "history"
  | "battle"
  | "report"
  | "physiology"
  | "seasons"
  | "leaderboard";

export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("history");
  const [selectedChallengeId, setSelectedChallengeId] = useState<string | null>(null);
  const [requestedEngine] = useState<EngineVersion>("auto");
  const [latestResponse] = useState<AcceptChallengeResponse | null>(null);
  const [historyRefreshKey, setHistoryRefreshKey] = useState(0);
  const [walletAccountId, setWalletAccountId] = useState(1);
  const [entryFeesById, setEntryFeesById] = useState<Record<string, number>>({});

  const handleSelectChallenge = (challengeId: string) => {
    setSelectedChallengeId(challengeId);
    setActiveTab("battle");
  };

  const handleHistoryLoaded = useCallback((items: ChallengeHistoryItem[]) => {
    const nextFees: Record<string, number> = {};
    for (const item of items) {
      if (typeof item.entry_fee === "number") {
        nextFees[item.challenge_id] = item.entry_fee;
      }
    }
    setEntryFeesById(nextFees);
  }, []);

  const handleCreated = () => {
    setHistoryRefreshKey((k) => k + 1);
  };

  const handleSettled = () => {
    setHistoryRefreshKey((k) => k + 1);
  };

  return (
    <main className="fightverse-app app-shell">
      <header>
        <div className="brand-title">
          <h1>FIGHTVERSE</h1>
          <span className="brand-version">v0.4.0</span>
        </div>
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
          <button
            type="button"
            aria-pressed={activeTab === "physiology"}
            onClick={() => setActiveTab("physiology")}
          >
            Fizjologia
          </button>
          <button
            type="button"
            aria-pressed={activeTab === "seasons"}
            onClick={() => setActiveTab("seasons")}
          >
            Sezony
          </button>
          <button
            type="button"
            aria-pressed={activeTab === "leaderboard"}
            onClick={() => setActiveTab("leaderboard")}
          >
            Ranking
          </button>
        </nav>
        <AuthSessionBar
          onSessionChange={(user) => {
            if (user?.account_id && user.account_id > 0) {
              setWalletAccountId(user.account_id);
            }
            setHistoryRefreshKey((k) => k + 1);
          }}
        />
        {selectedChallengeId && (
          <p role="status">Wybrane wyzwanie: {selectedChallengeId}</p>
        )}
      </header>

      {activeTab === "history" && (
        <section className="challenge-history-workspace">
          <ChallengeCreatePanel onCreated={handleCreated} />
          <ChallengeHistorySection
            key={historyRefreshKey}
            loadHistory={fetchChallengeHistory}
            onSelectChallenge={handleSelectChallenge}
            onHistoryLoaded={handleHistoryLoaded}
          />
        </section>
      )}

      {activeTab === "battle" && selectedChallengeId && (
        <section className="challenge-workspace">
          <ChallengeBattleScreen
            challengeId={selectedChallengeId}
            entryFee={entryFeesById[selectedChallengeId]}
            defaultEngine={requestedEngine === "auto" ? undefined : requestedEngine}
            onSettled={handleSettled}
          />
        </section>
      )}

      {activeTab === "report" && latestResponse && (
        <FightReportView
          response={latestResponse}
          requestedEngine={requestedEngine}
        />
      )}

      {activeTab === "physiology" && <FighterPhysiologyPanel />}

      {activeTab === "seasons" && <SeasonsStandingsPanel />}

      {activeTab === "leaderboard" && <FighterLeaderboardPanel />}

      <div className="wallet-controls">
        <label htmlFor="wallet-account-input">Konto portfela:</label>
        <input
          id="wallet-account-input"
          type="number"
          min={1}
          value={walletAccountId}
          onChange={(e) => setWalletAccountId(Math.max(1, Number(e.target.value) || 1))}
        />
      </div>
      <WalletPanel accountId={walletAccountId} refreshToken={historyRefreshKey} />
      <ShopPanel
        accountId={walletAccountId}
        onPurchased={() => setHistoryRefreshKey((prev) => prev + 1)}
      />
    </main>
  );
}

export default App;
