import React from "react";
import type { AcceptChallengeResponse, EngineVersion, FightReport } from "../api/challenges";

interface FightReportViewProps {
  response: AcceptChallengeResponse;
  requestedEngine?: EngineVersion;
}

export const FightReportView: React.FC<FightReportViewProps> = ({
  response,
  requestedEngine,
}) => {
  const report: FightReport = response.report ?? {};
  const effectiveEngine = report.engine_version ?? response.engine_version_used ?? "v1";
  const isFallback = Boolean(requestedEngine && effectiveEngine !== requestedEngine);

  const roundScores = Array.isArray(report.round_scores) ? report.round_scores : [];
  const events = Array.isArray(report.events) ? report.events : [];
  const physiologyDeltas = Array.isArray(report.physiology_deltas)
    ? report.physiology_deltas
    : [];
  const summaryLog = Array.isArray(report.summary_log) ? report.summary_log : [];
  const statsEntries = report.stats ? Object.entries(report.stats) : [];

  return (
    <article className="fight-report">
      <header>
        <h3>Raport walki — wyzwanie {response.challenge_id}</h3>
        <div>
          <span>Silnik: {effectiveEngine}</span>
          {isFallback && (
            <span role="status"> (fallback z {requestedEngine})</span>
          )}
        </div>
        <p>
          Zwycięzca: <strong>{report.winner_id ?? "Remis / brak danych"}</strong>
        </p>
      </header>

      {statsEntries.length > 0 && (
        <section>
          <h4>Statystyki</h4>
          <ul>
            {statsEntries.map(([key, value]) => (
              <li key={key}>
                {key}: {String(value)}
              </li>
            ))}
          </ul>
        </section>
      )}

      <section>
        <h4>Punktacja rund</h4>
        {roundScores.length > 0 ? (
          <table>
            <thead>
              <tr>
                <th>Runda</th>
                <th>Zawodnik A</th>
                <th>Zawodnik B</th>
              </tr>
            </thead>
            <tbody>
              {roundScores.map((r) => (
                <tr key={r.round}>
                  <td>{r.round}</td>
                  <td>{r.a}</td>
                  <td>{r.b}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p>Brak szczegółowej punktacji rund (tryb legacy / v1).</p>
        )}
      </section>

      <section>
        <h4>Fizjologia i kontuzje</h4>
        {physiologyDeltas.length > 0 ? (
          <ul>
            {physiologyDeltas.map((delta, idx) => (
              <li key={`${delta.fighterId}-${idx}`}>
                <strong>{delta.fighterId}</strong>
                {delta.staminaDelta !== undefined && ` | stamina: ${delta.staminaDelta}`}
                {delta.fatigueDelta !== undefined && ` | zmęczenie: ${delta.fatigueDelta}`}
                {delta.injuries && delta.injuries.length > 0 && (
                  <span> | kontuzje: {delta.injuries.join(", ")}</span>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p>Brak danych fizjologii dla tego wpisu.</p>
        )}
      </section>

      <section>
        <h4>Przebieg walki</h4>
        {events.length > 0 ? (
          <ol>
            {events.map((ev, idx) => (
              <li key={`${ev.type}-${idx}`}>
                {ev.round !== undefined ? `[R${ev.round}] ` : ""}
                <strong>{ev.type}:</strong> {ev.summary}
              </li>
            ))}
          </ol>
        ) : summaryLog.length > 0 ? (
          <ul>
            {summaryLog.map((line, idx) => (
              <li key={idx}>{line}</li>
            ))}
          </ul>
        ) : (
          <p>Brak logów zdarzeń dla tego wpisu.</p>
        )}
      </section>
      {events.length > 0 && (
        <section>
          <h4>Zdarzenia walki</h4>
          <ul>
            {events.map((ev, idx) => (
              <li key={idx}>
                {typeof ev === "string" ? ev : JSON.stringify(ev)}
              </li>
            ))}
          </ul>
        </section>
      )}

      {summaryLog.length > 0 && (
        <section>
          <h4>Dziennik podsumowania</h4>
          <ol>
            {summaryLog.map((line, idx) => (
              <li key={idx}>
                {typeof line === "string" ? line : JSON.stringify(line)}
              </li>
            ))}
          </ol>
        </section>
      )}
    </article>
  );
};

