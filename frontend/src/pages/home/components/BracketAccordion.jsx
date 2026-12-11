import React, { useState, useEffect, useCallback, useRef } from 'react';
import apiClient from '@api/client';
import { LoadingState } from '@components/common/AsyncState';
import { useActiveLeague } from '@context/LeagueContext';
/* ignore-breakpoints */

export default function BracketAccordion({
  leagueId: propLeagueId,
  showHistoricalToggle = true,
  historicalOnly = false,
  canGenerate = false,
}) {
  const [bracket, setBracket] = useState(null);
  const [loading, setLoading] = useState(false);
  const contextLeagueId = useActiveLeague();
  const leagueId = propLeagueId || contextLeagueId;
  const currentSeason = new Date().getUTCFullYear();
  const [season, setSeason] = useState(currentSeason);
  const [seasons, setSeasons] = useState([]);
  const [seasonsLoaded, setSeasonsLoaded] = useState(false);
  const [seasonError, setSeasonError] = useState('');
  const [bracketError, setBracketError] = useState('');
  const [bracketNotFound, setBracketNotFound] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [view, setView] = useState('championship'); // or 'consolation'
  const [historicalMode, setHistoricalMode] = useState(Boolean(historicalOnly));
  const [ownerNameById, setOwnerNameById] = useState({});
  const requestId = useRef(0);

  const formatTiebreakToken = (token) => {
    if (!token) return '-';
    return String(token).replaceAll('_', ' ');
  };

  const formatMetaSource = (source) => {
    if (!source) return 'Live data';
    return String(source).replaceAll('_', ' ');
  };

  const hasConsolation = Boolean(
    bracket?.seeding_policy?.playoff_consolation || bracket?.consolation?.length
  );
  const teamName = (id) => {
    if (!id) return 'TBD';
    return (!(historicalMode || historicalOnly) && ownerNameById[Number(id)]) || `Team ${id}`;
  };

  const invalidateBracket = useCallback(() => {
    requestId.current += 1;
    setBracket(null);
    setBracketNotFound(false);
    setBracketError('');
    setLoading(false);
  }, []);

  useEffect(() => {
    if (view === 'consolation' && !hasConsolation) {
      setView('championship');
    }
  }, [view, hasConsolation]);

  const renderTeamLine = ({
    teamId,
    seed,
    isDivisionWinner,
    divisionName,
    align = 'left',
  }) => {
    const alignmentClass = align === 'right' ? 'text-right' : 'text-left';
    return (
      <div className={`flex flex-col ${alignmentClass}`}>
        <span className="font-semibold text-slate-900 dark:text-slate-100">
          {teamName(teamId)}
        </span>
        <div className="flex flex-wrap gap-1 mt-1">
          {seed ? (
            <span className="rounded border border-slate-300 bg-slate-100 px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-slate-600 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-300">
              Seed {seed}
            </span>
          ) : null}
          {isDivisionWinner ? (
            <span className="rounded border border-cyan-600 bg-cyan-50 px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-cyan-700 dark:border-cyan-700 dark:bg-cyan-950/60 dark:text-cyan-300">
              Division Winner
            </span>
          ) : null}
          {divisionName ? (
            <span className="rounded border border-slate-300 bg-slate-100 px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-slate-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400">
              {divisionName}
            </span>
          ) : null}
        </div>
      </div>
    );
  };



  useEffect(() => {
    if (!leagueId || historicalMode || historicalOnly) return undefined;

    let active = true;
    setOwnerNameById({});
    const fetchOwnerNames = async () => {
      try {
        const res = await apiClient.get(`/leagues/owners?league_id=${leagueId}`);
        const rows = Array.isArray(res.data) ? res.data : [];
        const map = {};
        for (const owner of rows) {
          map[Number(owner.id)] = owner.team_name || owner.username || `Team ${owner.id}`;
        }
        if (active) setOwnerNameById(map);
      } catch {
        if (active) setOwnerNameById({});
      }
    };

    fetchOwnerNames();
    return () => { active = false; };
  }, [leagueId, historicalMode, historicalOnly]);

  // Load existing seasons without making the current season an implicit history fallback.
  useEffect(() => {
    if (!leagueId) {
      setSeasons([]);
      setSeasonsLoaded(true);
      return;
    }

    let active = true;
    setSeasonsLoaded(false);
    setSeasonError('');
    const fetchSeasons = async () => {
      try {
        const res = await apiClient.get(
          `/playoffs/seasons?league_id=${leagueId}`
        );
        // some backend variants accidentally wrap the list in an object
        let list = res.data;
        if (!Array.isArray(list) && list && Array.isArray(list.seasons)) {
          list = list.seasons;
        }
        if (!Array.isArray(list)) {
          list = [];
        }
        const validSeasons = [...new Set(
          list.map(Number).filter((value) => Number.isInteger(value))
        )].sort((a, b) => b - a);
        if (active) {
          setSeasons(validSeasons);
        }
      } catch {
        if (active) {
          setSeasons([]);
          setSeasonError('Unable to load playoff seasons.');
        }
      } finally {
        if (active) setSeasonsLoaded(true);
      }
    };
    fetchSeasons();
    return () => {
      active = false;
    };
  }, [leagueId]);

  useEffect(() => {
    if (historicalOnly && !historicalMode) {
      setHistoricalMode(true);
      return;
    }
    if (!historicalMode && !historicalOnly) {
      setSeason(currentSeason);
      return;
    }
    if (!seasonsLoaded) return;

    const historicalSeasons = seasons.filter((value) => value < currentSeason);
    if (historicalSeasons.length === 0) {
      setSeason(null);
    } else if (!historicalSeasons.includes(Number(season))) {
      setSeason(historicalSeasons[0]);
    }
  }, [historicalMode, currentSeason, seasons, season, historicalOnly, seasonsLoaded]);

  const loadBracket = useCallback(async (targetSeason) => {
    const request = ++requestId.current;
    setLoading(true);
    setBracket(null);
    setBracketError('');
    setBracketNotFound(false);
    try {
      const res = await apiClient.get(
        `/playoffs/bracket?league_id=${leagueId}&season=${targetSeason}`
      );
      if (request === requestId.current) setBracket(res.data);
    } catch (error) {
      if (request !== requestId.current) return;
      setBracket(null);
      if (error?.response?.status === 404) {
        setBracketNotFound(true);
      } else {
        setBracketError('Unable to load playoff bracket.');
      }
    } finally {
      if (request === requestId.current) setLoading(false);
    }
  }, [leagueId]);

  useEffect(() => {
    invalidateBracket();
    if (!leagueId || historicalMode || historicalOnly) return invalidateBracket;
    loadBracket(currentSeason);
    return invalidateBracket;
  }, [leagueId, historicalMode, historicalOnly, currentSeason, loadBracket, invalidateBracket]);

  useEffect(() => {
    if (!leagueId || (!historicalMode && !historicalOnly) || !seasonsLoaded) return undefined;
    const historicalSeasons = seasons.filter((value) => value < currentSeason);
    if (!historicalSeasons.includes(Number(season))) return undefined;
    loadBracket(season);
    return invalidateBracket;
  }, [
    leagueId,
    season,
    historicalMode,
    currentSeason,
    historicalOnly,
    seasonsLoaded,
    seasons,
    loadBracket,
    invalidateBracket,
  ]);

  const generateCurrentBracket = async () => {
    const request = requestId.current;
    setGenerating(true);
    setBracketError('');
    try {
      await apiClient.post('/playoffs/generate', {
        league_id: Number(leagueId),
        season: currentSeason,
      });
      if (request !== requestId.current) return;
      await loadBracket(currentSeason);
    } catch (error) {
      if (request !== requestId.current) return;
      if (error?.response?.status === 409) {
        await loadBracket(currentSeason);
      } else {
        const detail = error?.response?.data?.detail;
        setBracketError(
          typeof detail === 'string' ? detail : 'Unable to generate playoff bracket.'
        );
      }
    } finally {
      setGenerating(false);
    }
  };

  const renderMatchCard = (m = {}) => {
    const id = m.match_id || 'unknown';
    return (
      <div
        key={id}
        className="border border-slate-300 rounded p-2 mb-2 bg-white dark:border-slate-700 dark:bg-slate-900/30 min-w-[220px]"
      >
        <div className="text-xs text-slate-500 flex items-center justify-between gap-2 dark:text-slate-400">
          <span>{id}</span>
          {m.round ? (
            <span className="rounded border border-slate-300 px-1.5 py-0.5 uppercase tracking-wide text-[10px] dark:border-slate-700">
              Round {m.round}
            </span>
          ) : null}
        </div>
        {m.is_bye ? (
          <div className="text-sm text-yellow-600 dark:text-yellow-400">
            BYE - {teamName(m.team_1_id)} advances
          </div>
        ) : (
          <div className="text-sm flex justify-between gap-2">
            {renderTeamLine({
              teamId: m.team_1_id,
              seed: m.team_1_seed,
              isDivisionWinner: m.team_1_is_division_winner,
              divisionName: m.team_1_division_name,
            })}
            <span className="text-slate-400 dark:text-slate-400">vs</span>
            {renderTeamLine({
              teamId: m.team_2_id,
              seed: m.team_2_seed,
              isDivisionWinner: m.team_2_is_division_winner,
              divisionName: m.team_2_division_name,
              align: 'right',
            })}
          </div>
        )}
        {m.winner_to ? (
          <div className="mt-2 text-[11px] text-slate-500 dark:text-slate-400">Winner advances to next round</div>
        ) : null}
      </div>
    );
  };

  const renderMatches = (matches, bracketType = 'championship') => {
    if (!matches || !Array.isArray(matches)) return null;
    const grouped = matches.reduce((acc, match) => {
      const key = String(match.round || 1);
      if (!acc[key]) acc[key] = [];
      acc[key].push(match);
      return acc;
    }, {});
    const roundKeys = Object.keys(grouped)
      .map((r) => Number(r))
      .sort((a, b) => a - b);
    const roundLabels = bracket?.seeding_policy?.round_labels?.[bracketType] || {};

    return (
      <div className="overflow-x-auto">
        <div className="flex gap-4 pb-2 min-w-max">
          {roundKeys.map((roundNum) => (
            <div key={roundNum} className="min-w-[250px]">
              <div className="mb-2 text-xs uppercase tracking-wider text-slate-600 dark:text-slate-400">
                {roundLabels[String(roundNum)] || `Round ${roundNum}`}
              </div>
              {grouped[String(roundNum)].map((match) => renderMatchCard(match))}
            </div>
          ))}
        </div>
      </div>
    );
  };

  const selectedSeason = historicalMode || historicalOnly ? season : currentSeason;
  const historicalSeasons = seasons.filter((value) => value < currentSeason);
  const noHistoricalSeasons = seasonsLoaded && historicalSeasons.length === 0;
  const noHistoricalBracket = noHistoricalSeasons && (historicalMode || historicalOnly);
  const championshipMatchCount = Array.isArray(bracket?.championship) ? bracket.championship.length : 0;
  const consolationMatchCount = Array.isArray(bracket?.consolation) ? bracket.consolation.length : 0;

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center gap-3">
        {showHistoricalToggle && !historicalOnly ? (
          <button
            type="button"
            onClick={() => setHistoricalMode((prev) => !prev)}
            className="rounded border border-slate-300 bg-slate-100 px-2 py-1 text-xs text-slate-700 hover:bg-slate-200 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
          >
            {historicalMode ? 'Show Current Season' : 'See Historical'}
          </button>
        ) : null}

        {(historicalMode || historicalOnly) && historicalSeasons.length > 0 ? (
          <>
            <label className="text-xs">Season:</label>
            <select
              className="rounded border border-slate-300 bg-white p-1 text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              value={season}
              onChange={(e) => setSeason(Number(e.target.value))}
            >
              {historicalSeasons.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </>
        ) : null}
      </div>

      <details
        open
        className="rounded-xl border border-slate-200 bg-white p-4 shadow-xl dark:border-slate-800 dark:bg-slate-900/50"
      >
        <summary className="cursor-pointer text-lg font-bold text-slate-900 flex items-center justify-start dark:text-white">
          Playoff Bracket
        </summary>

        {loading && <LoadingState message="Loading..." className="mt-2" />}
        {seasonError && (
          <div role="alert" className="mt-2 text-sm text-red-600 dark:text-red-400">
            {seasonError}
          </div>
        )}
        {bracketError && (
          <div role="alert" className="mt-2 text-sm text-red-600 dark:text-red-400">
            {bracketError}
          </div>
        )}
        {!loading && !seasonError && noHistoricalSeasons && (historicalMode || historicalOnly) && (
          <div className="mt-2 italic text-slate-600 dark:text-slate-500">
            No historical playoff brackets are available.
          </div>
        )}
        {!loading && bracket && (
          <div className="mt-4">
            {bracket.meta ? (
              <div className="mb-4 rounded border border-amber-300/80 bg-amber-50 p-3 text-xs text-amber-800 dark:border-amber-700/60 dark:bg-amber-950/30 dark:text-amber-100">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-bold uppercase tracking-wider text-amber-700 dark:text-amber-200">
                    Bracket Source
                  </span>
                  <span className="rounded border border-amber-400/70 bg-amber-100 px-2 py-1 uppercase tracking-wide text-[10px] text-amber-800 dark:border-amber-700/70 dark:bg-amber-900/40 dark:text-amber-100">
                    {formatMetaSource(bracket.meta.source)}
                  </span>
                  {bracket.meta.is_partial ? (
                    <span className="rounded border border-amber-500/70 bg-amber-100 px-2 py-1 uppercase tracking-wide text-[10px] text-amber-700 dark:border-amber-600/70 dark:bg-amber-900/20 dark:text-amber-200">
                      Partial Data
                    </span>
                  ) : null}
                </div>
                {Array.isArray(bracket.meta.warnings) && bracket.meta.warnings.length > 0 ? (
                  <div className="mt-2 space-y-1 text-amber-100/90">
                    {bracket.meta.warnings.map((warning, idx) => (
                      <div key={`${idx}-${warning}`}>{warning}</div>
                    ))}
                  </div>
                ) : null}
              </div>
            ) : null}

            {bracket.seeding_policy ? (
              <div className="mb-4 rounded border border-slate-300 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-900/40">
                <div className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-2 dark:text-slate-300">
                  Seeding Policy
                </div>
                <div className="flex flex-wrap gap-2 mb-2">
                  {bracket.seeding_policy.playoff_qualifiers ? (
                    <span className="rounded border border-indigo-600 bg-indigo-50 px-2 py-1 text-[10px] uppercase tracking-wide text-indigo-700 dark:border-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                      {bracket.seeding_policy.playoff_qualifiers} Team Playoff
                    </span>
                  ) : null}
                  {bracket.seeding_policy.playoff_reseed ? (
                    <span className="rounded border border-violet-600 bg-violet-50 px-2 py-1 text-[10px] uppercase tracking-wide text-violet-700 dark:border-violet-700 dark:bg-violet-950/60 dark:text-violet-300">
                      Reseeding
                    </span>
                  ) : null}
                  {bracket.seeding_policy.playoff_consolation ? (
                    <span className="rounded border border-amber-600 bg-amber-50 px-2 py-1 text-[10px] uppercase tracking-wide text-amber-700 dark:border-amber-700 dark:bg-amber-950/60 dark:text-amber-300">
                      Consolation Bracket
                    </span>
                  ) : null}
                  {bracket.seeding_policy.division_winners_top_seeds ? (
                    <span className="rounded border border-cyan-600 bg-cyan-50 px-2 py-1 text-[10px] uppercase tracking-wide text-cyan-700 dark:border-cyan-700 dark:bg-cyan-950/60 dark:text-cyan-300">
                      Division Winners Top Seeds
                    </span>
                  ) : null}
                  {bracket.seeding_policy.wildcards_by_overall_record ? (
                    <span className="rounded border border-slate-300 bg-slate-100 px-2 py-1 text-[10px] uppercase tracking-wide text-slate-600 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-300">
                      Wildcards by Overall Record
                    </span>
                  ) : null}
                </div>
                {Array.isArray(bracket.seeding_policy.tiebreak_chain) && (
                  <div className="text-xs text-slate-600 dark:text-slate-400">
                    Tiebreak chain:{' '}
                    {bracket.seeding_policy.tiebreak_chain
                      .map((token) => formatTiebreakToken(token))
                      .join(' > ')}
                  </div>
                )}
              </div>
            ) : null}

            {/* selector for which bracket view to display */}
            <div className="mb-4 flex items-center gap-2">
              <label className="text-xs">View:</label>
              <select
                className="rounded border border-slate-300 bg-white p-1 text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
                value={view}
                onChange={(e) => setView(e.target.value)}
              >
                <option value="championship">Champion</option>
                {hasConsolation ? (
                  <option value="consolation">Toilet Bowl</option>
                ) : null}
              </select>
            </div>
            <h3 className="text-sm text-slate-600 mb-2 uppercase dark:text-slate-400">
              {view === 'championship' ? 'Champion' : 'Toilet Bowl'}
            </h3>
            {view === 'championship' && bracket.champion ? (
              <div className="mb-3 text-xs text-emerald-600 dark:text-emerald-300">
                Champion: {bracket.champion.team_name}
              </div>
            ) : null}
            {view === 'consolation' && bracket.toilet_bowl_winner ? (
              <div className="mb-3 text-xs text-cyan-600 dark:text-cyan-300">
                Toilet Bowl Winner: {bracket.toilet_bowl_winner.team_name}
              </div>
            ) : null}
            <div>
              {renderMatches(
                view === 'championship'
                  ? bracket.championship
                  : bracket.consolation,
                view
              )}
            </div>
            {(view === 'championship' ? championshipMatchCount === 0 : consolationMatchCount === 0) && (
              <div className="mt-3 text-xs text-slate-600 dark:text-slate-400">
                No {view} bracket matchups are stored for season {selectedSeason}.
              </div>
            )}
          </div>
        )}

        {!loading && !bracket && (!bracketError || bracketNotFound) && (!seasonError || !(historicalMode || historicalOnly)) && !noHistoricalBracket &&
          (!(historicalMode || historicalOnly) || seasonsLoaded) && (
          <div className="mt-2">
            <div className="italic text-slate-600 dark:text-slate-500">
              No bracket data for season {selectedSeason}.
            </div>
            {bracketNotFound && canGenerate && !historicalMode && !historicalOnly && (
              <button
                type="button"
                onClick={generateCurrentBracket}
                disabled={generating}
                className="mt-3 rounded bg-cyan-700 px-3 py-2 text-sm font-semibold text-white hover:bg-cyan-800 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {generating ? 'Generating bracket...' : 'Generate bracket'}
              </button>
            )}
          </div>
        )}

        {/* season picker above the summary */}
      </details>
    </>
  );
}
