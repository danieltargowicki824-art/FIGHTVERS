import { useEffect, useMemo, useState } from "react";
import { ApiError, FightverseApiClient } from "./api/client";
import type { Challenge, Fighter, Season, SeasonStanding } from "./api/types";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

type Tab = "leaderboard" | "challenges" | "seasons";

function formatApiError(err: unknown, fallback: string): string {
  const apiErr = err as ApiError | undefined;
  const status = apiErr?.status;
  const detail = apiErr?.detail;
  if (status === 403) return detail ? `Brak uprawnie? (403): ${detail}` : "Brak uprawnie? (403).";
  if (status === 404) return detail ? `Nie znaleziono (404): ${detail}` : "Nie znaleziono zasobu (404).";
  if (status === 409) return detail ? `Konflikt (409): ${detail}` : "Konflikt stanu (409).";
  if (status === 422) return detail ? `B??d danych (422): ${detail}` : "Nieprawid?owe dane wej?ciowe (422).";
  return detail || fallback;
}

const WEIGHT_CLASSES = ["LW", "WW", "MW", "LHW", "HW"];

export function App() {
  const [tab, setTab] = useState<Tab>("leaderboard");
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [user, setUser] = useState<string | null>(null);
  const [accountId, setAccountId] = useState<number | null>(null);

  const [leaderboard, setLeaderboard] = useState<Fighter[]>([]);
  const [myFighters, setMyFighters] = useState<Fighter[]>([]);
  const [challenges, setChallenges] = useState<Challenge[]>([]);
  const [seasons, setSeasons] = useState<Season[]>([]);
  const [standings, setStandings] = useState<SeasonStanding[]>([]);
  const [selectedSeasonId, setSelectedSeasonId] = useState<number | null>(null);
  const [challengeStatusFilter, setChallengeStatusFilter] = useState<string>("ALL");
  const [enrollFighterId, setEnrollFighterId] = useState<string>("");

  const [ringName, setRingName] = useState("");
  const [weightClass, setWeightClass] = useState("MW");
  const [stance, setStance] = useState("ORTHODOX");

  const [challengerId, setChallengerId] = useState("");
  const [defenderId, setDefenderId] = useState("");

  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const client = useMemo(
    () =>
      new FightverseApiClient({
        baseUrl: API_URL,
        onUnauthorized: () => {
          setUser(null);
          setAccountId(null);
          setMyFighters([]);
          setError("Sesja wygasła (401). Zaloguj się ponownie.");
        },
      }),
    []
  );

  async function loadLeaderboard() {
    try {
      setError(null);
      const rows = await client.listLeaderboard(undefined, 20);
      setLeaderboard(rows);
    } catch (e) {
      setError(formatApiError(e, "Nie udało się pobrać rankingu."));
    }
  }

  async function loadChallenges() {
    try {
      setError(null);
      const rows = await client.listChallenges();
      setChallenges(rows);
    } catch (e) {
      setError(formatApiError(e, "Nie udało się pobrać wyzwań."));
    }
  }

  async function loadSeasons() {
    try {
      setError(null);
      const rows = await client.listSeasons();
      setSeasons(rows);
      if (rows.length > 0 && selectedSeasonId === null) {
        const firstId = rows[0].id;
        setSelectedSeasonId(firstId);
        const st = await client.getSeasonStandings(firstId);
        setStandings(st);
      }
    } catch (e) {
      setError(formatApiError(e, "Nie udało się pobrać sezonów."));
    }
  }

  async function loadAccountFighters(accId: number) {
    try {
      const rows = await client.listAccountFighters(accId);
      setMyFighters(rows);
      if (rows.length > 0 && !challengerId) {
        setChallengerId(String(rows[0].id));
      }
    } catch {
      setMyFighters([]);
    }
  }

  useEffect(() => {
    void loadLeaderboard();
    void loadChallenges();
    void loadSeasons();
  }, []);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    try {
      setError(null);
      setStatusMsg(null);
      const res = await client.login(identifier, password);
      client.setToken(res.access_token);
      setUser(res.username);
      setAccountId(res.account_id);
      setStatusMsg(`Zalogowano jako ${res.username} (account #${res.account_id}).`);
      await Promise.all([loadLeaderboard(), loadAccountFighters(res.account_id)]);
    } catch (e) {
      setError(formatApiError(e, "Błąd logowania."));
    }
  }

  async function handleCreateFighter(e: React.FormEvent) {
    e.preventDefault();
    if (accountId === null) {
      setError("Najpierw zaloguj się, aby utworzyć zawodnika.");
      return;
    }
    try {
      setError(null);
      setStatusMsg(null);
      await client.createFighter({
        account_id: accountId,
        ring_name: ringName.trim(),
        weight_class: weightClass,
        stance,
      });
      setRingName("");
      setStatusMsg("Utworzono zawodnika.");
      await Promise.all([loadLeaderboard(), loadAccountFighters(accountId)]);
    } catch (e) {
      setError(formatApiError(e, "Nie udało się utworzyć zawodnika."));
    }
  }

  async function handleCreateChallenge(e: React.FormEvent) {
    e.preventDefault();
    try {
      setError(null);
      setStatusMsg(null);
      await client.createChallenge({
        challenger_fighter_id: Number(challengerId),
        challenged_fighter_id: Number(defenderId),
      });
      setStatusMsg("Wysłano wyzwanie.");
      await loadChallenges();
    } catch (e) {
      setError(formatApiError(e, "Nie udało się wysłać wyzwania."));
    }
  }

  async function handleChallengeAction(id: number, action: "accept" | "decline") {
    try {
      setError(null);
      setStatusMsg(null);
      if (action === "accept") {
        await client.acceptChallenge(id);
        setStatusMsg(`Zaakceptowano wyzwanie #${id} i rozegrano walkę.`);
      } else {
        await client.declineChallenge(id);
        setStatusMsg(`Odrzucono wyzwanie #${id}.`);
      }
      await Promise.all([loadChallenges(), loadLeaderboard()]);
    } catch (e) {
      setError(formatApiError(e, "Operacja na wyzwaniu nie powiodła się."));
    }
  }

  async function handleEnrollSeason(e: React.FormEvent) {
    e.preventDefault();
    if (selectedSeasonId === null) {
      setError("Najpierw wybierz sezon.");
      return;
    }
    const fighterId = Number(enrollFighterId || myFighters[0]?.id || 0);
    if (!fighterId) {
      setError("Wybierz zawodnika, aby zapisa? go do sezonu.");
      return;
    }
    try {
      setError(null);
      setStatusMsg(null);
      await client.enrollSeason(selectedSeasonId, fighterId);
      setStatusMsg(`Zapisano zawodnika #${fighterId} do sezonu #${selectedSeasonId}.`);
      const st = await client.getSeasonStandings(selectedSeasonId);
      setStandings(st);
    } catch (err) {
      setError(formatApiError(err, "Nie uda?o si? zapisa? zawodnika do sezonu."));
    }
  }

  async function handleSelectSeason(seasonId: number) {
    setSelectedSeasonId(seasonId);
    try {
      setError(null);
      const st = await client.getSeasonStandings(seasonId);
      setStandings(st);
    } catch (e) {
      setError(formatApiError(e, "Nie udało się pobrać tabeli sezonu."));
    }
  }

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 920, margin: "2rem auto", padding: "0 1rem" }}>
      <h1>FIGHTVERSE</h1>

      <form onSubmit={handleLogin} style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
        <input
          placeholder="Email lub login"
          value={identifier}
          onChange={(e) => setIdentifier(e.target.value)}
        />
        <input
          type="password"
          placeholder="Hasło"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <button type="submit">Zaloguj</button>
        {user && (
          <span>
            Zalogowano: <strong>{user}</strong> (#{accountId})
          </span>
        )}
      </form>

      {error && <p style={{ color: "#b91c1c" }}>{error}</p>}
      {statusMsg && <p style={{ color: "#15803d" }}>{statusMsg}</p>}

      <nav style={{ display: "flex", gap: 8, marginBottom: 20 }}>
        <button type="button" onClick={() => setTab("leaderboard")} disabled={tab === "leaderboard"}>
          Leaderboard
        </button>
        <button type="button" onClick={() => setTab("challenges")} disabled={tab === "challenges"}>
          Challenges
        </button>
        <button type="button" onClick={() => setTab("seasons")} disabled={tab === "seasons"}>
          Seasons
        </button>
      </nav>

      {tab === "leaderboard" && (
        <section>
          <h2>Leaderboard</h2>
          <pre>{JSON.stringify(leaderboard, null, 2)}</pre>

          <h3>Nowy zawodnik</h3>
          <form onSubmit={handleCreateFighter} style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <input
              placeholder="Ring name"
              value={ringName}
              onChange={(e) => setRingName(e.target.value)}
              required
            />
            <select value={weightClass} onChange={(e) => setWeightClass(e.target.value)}>
              {WEIGHT_CLASSES.map((wc) => (
                <option key={wc} value={wc}>
                  {wc}
                </option>
              ))}
            </select>
            <select value={stance} onChange={(e) => setStance(e.target.value)}>
              <option value="ORTHODOX">ORTHODOX</option>
              <option value="SOUTHPAW">SOUTHPAW</option>
              <option value="SWITCH">SWITCH</option>
            </select>
            <button type="submit" disabled={accountId === null}>
              Utwórz zawodnika
            </button>
          </form>

          {myFighters.length > 0 && (
            <>
              <h3>Moje konta zawodników</h3>
              <pre>{JSON.stringify(myFighters, null, 2)}</pre>
            </>
          )}
        </section>
      )}

      {tab === "challenges" && (
        <section>
          <h2>Challenges</h2>
          <form onSubmit={handleCreateChallenge} style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
            <input
              type="number"
              placeholder="Challenger Fighter ID"
              value={challengerId}
              onChange={(e) => setChallengerId(e.target.value)}
              required
            />
            <input
              type="number"
              placeholder="Defender Fighter ID"
              value={defenderId}
              onChange={(e) => setDefenderId(e.target.value)}
              required
            />
            <button type="submit">Wyślij wyzwanie</button>
          </form>
          <div style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 12 }}>
            <label htmlFor="challenge-status-filter">Status:</label>
            <select
              id="challenge-status-filter"
              value={challengeStatusFilter}
              onChange={(e) => setChallengeStatusFilter(e.target.value)}
            >
              <option value="ALL">ALL</option>
              <option value="PENDING">PENDING</option>
              <option value="ACCEPTED">ACCEPTED</option>
              <option value="DECLINED">DECLINED</option>
            </select>
          </div>

          <ul style={{ listStyle: "none", padding: 0, display: "grid", gap: 8 }}>
            {challenges.filter((c) => challengeStatusFilter === "ALL" || c.status === challengeStatusFilter).map((ch) => (
              <li key={ch.id} style={{ border: "1px solid #d1d5db", padding: 12, borderRadius: 6 }}>
                <div>
                  <strong>#{ch.id}</strong> — {ch.challenger_fighter_id} vs {ch.challenged_fighter_id} ({ch.status})
                </div>
                {ch.status === "PENDING" && (
                  <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                    <button type="button" onClick={() => void handleChallengeAction(ch.id, "accept")}>
                      Akceptuj (symuluj)
                    </button>
                    <button type="button" onClick={() => void handleChallengeAction(ch.id, "decline")}>
                      Odrzuć
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}

      {tab === "seasons" && (
        <section>
          <h2>Seasons</h2>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
            {seasons.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => void handleSelectSeason(s.id)}
                style={{ fontWeight: selectedSeasonId === s.id ? 700 : 400 }}
              >
                #{s.id} {s.name ?? s.weight_class ?? ""}
              </button>
            ))}
          </div>

          <h3>Zapisz zawodnika do sezonu</h3>
          <form onSubmit={handleEnrollSeason} style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
            <select
              value={enrollFighterId || (myFighters[0] ? String(myFighters[0].id) : "")}
              onChange={(e) => setEnrollFighterId(e.target.value)}
              disabled={selectedSeasonId === null || myFighters.length === 0}
            >
              {myFighters.length === 0 ? (
                <option value="">Brak zawodnik?w (zaloguj si? i utw?rz zawodnika)</option>
              ) : (
                myFighters.map((f) => (
                  <option key={f.id} value={String(f.id)}>
                    #{f.id} {f.ring_name} ({f.weight_class})
                  </option>
                ))
              )}
            </select>
            <button type="submit" disabled={selectedSeasonId === null || myFighters.length === 0}>
              Zapisz do sezonu
            </button>
          </form>

          <h3>Standings</h3>
          <pre>{JSON.stringify(standings, null, 2)}</pre>
        </section>
      )}
    </main>
  );
}


