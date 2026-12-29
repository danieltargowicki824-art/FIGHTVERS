import { useState } from "react";
import { fetchChallengeHistory } from "./api/challenges";
import { ChallengeHistorySection } from "./components/ChallengeHistorySection";

export function App() {
  const [selectedChallengeId, setSelectedChallengeId] = useState<string | null>(null);

  return (
    <main className="fightverse-app">
      <header>
        <h1>FIGHTVERSE</h1>
        {selectedChallengeId && (
          <p role="status">Wybrane wyzwanie: {selectedChallengeId}</p>
        )}
      </header>

      <ChallengeHistorySection
        loadHistory={fetchChallengeHistory}
        onSelectChallenge={(challengeId) => setSelectedChallengeId(challengeId)}
      />
    </main>
  );
}

export default App;
