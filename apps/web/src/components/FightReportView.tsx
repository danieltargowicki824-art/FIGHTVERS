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
          <span data-testid="engine-badge" data-engine={effectiveEngine}>
            Silnik: {effectiveEngine}
          </span>
          {isFallback && <span role="status"> (fallback z {requestedEngine})</span>}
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
              {roundScores.map((r, idx) => (
                <tr key={r.round !== undefined ? `round-${r.round}-${idx}` : `round-${idx}`}>
                  <td>{r.round ?? idx + 1}</td>
                  <td>{r.a ?? r.fighter_a ?? "-"}</td>
                  <td>{r.b ?? r.fighter_b ?? "-"}</td>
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
            {physiologyDeltas.map((delta, idx) => {
              const injuries = Array.isArray(delta.injuries)
                ? delta.injuries.map((inj) =>
                    typeof inj === "string" ? inj : JSON.stringify(inj)
                  )
                : [];
              const fatigueDelta = (delta as { fatigueDelta?: unknown }).fatigueDelta;

              return (
                <li key={`${delta.fighterId}-${idx}`}>
                  <strong>{delta.fighterId}</strong>
                  {delta.staminaDelta !== undefined && ` | stamina: ${delta.staminaDelta}`}
                  {fatigueDelta !== undefined && ` | zmęczenie: ${String(fatigueDelta)}`}
                  {injuries.length > 0 && <span> | kontuzje: {injuries.join(", ")}</span>}
                </li>
              );
            })}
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
              <li key={`${ev.type ?? "event"}-${idx}`}>
                {ev.round !== undefined ? `[R${ev.round}] ` : ""}
                <strong>{ev.type ?? "zdarzenie"}:</strong> {ev.summary ?? ev.description ?? ""}
              </li>
            ))}
          </ol>
        ) : summaryLog.length > 0 ? (
          <ul>
            {summaryLog.map((line, idx) => (
              <li key={`${idx}-${line.slice(0, 24)}`}>{line}</li>
            ))}
          </ul>
        ) : (
          <p>Brak logów zdarzeń dla tego wpisu.</p>
        )}
      </section>
    </article>
  );
};