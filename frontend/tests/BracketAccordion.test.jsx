import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';

vi.mock('../src/api/client', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

import apiClient from '../src/api/client';
import BracketAccordion from '../src/pages/home/components/BracketAccordion';

describe('BracketAccordion', () => {
  const currentSeason = new Date().getUTCFullYear();
  beforeEach(() => {
    vi.resetAllMocks();
  });

  test('renders bracket fallback source and warnings', async () => {
    const user = userEvent.setup();
    apiClient.post.mockResolvedValue({ data: {} });
    apiClient.get.mockImplementation((url) => {
      if (url === '/leagues/owners?league_id=1') {
        return Promise.resolve({
          data: [
            { id: 1, team_name: 'Alpha' },
            { id: 4, team_name: 'Delta' },
          ],
        });
      }
      if (url === `/playoffs/bracket?league_id=1&season=${currentSeason}`) {
        return Promise.resolve({
          data: {
            championship: [
              {
                match_id: 'm1',
                round: 1,
                team_1_id: 1,
                team_2_id: 4,
                team_1_seed: 1,
                team_2_seed: 4,
              },
            ],
            consolation: [],
            seeding_policy: {
              division_winners_top_seeds: true,
              wildcards_by_overall_record: true,
              playoff_qualifiers: 8,
              playoff_reseed: true,
              playoff_consolation: false,
              tiebreak_chain: ['overall_record', 'points_for'],
              round_labels: {
                championship: { '1': 'Semifinals' },
              },
            },
            meta: {
              source: 'matches_fallback',
              is_partial: true,
              warnings: ['Historical season snapshot is unavailable; only persisted playoff match rows are shown.'],
            },
          },
        });
      }
      if (url === '/playoffs/seasons?league_id=1') {
        return Promise.resolve({ data: [currentSeason, currentSeason - 1] });
      }
      return Promise.reject(new Error(`Unknown URL: ${url}`));
    });

    render(<BracketAccordion leagueId={1} />);

    await user.click(screen.getByText(/playoff bracket/i));

    expect(await screen.findByText(/Bracket Source/i)).toBeInTheDocument();
    expect(apiClient.post).not.toHaveBeenCalled();
    expect(screen.getByText(/matches fallback/i)).toBeInTheDocument();
    expect(screen.getByText(/Partial Data/i)).toBeInTheDocument();
    expect(screen.getByText(/Historical season snapshot is unavailable/i)).toBeInTheDocument();
    expect(screen.getByText(/Division Winners Top Seeds/i)).toBeInTheDocument();
    expect(screen.getByText(/8 Team Playoff/i)).toBeInTheDocument();
    expect(screen.getByText(/Reseeding/i)).toBeInTheDocument();
    expect(screen.getByText(/Alpha/i)).toBeInTheDocument();
    expect(screen.getByText(/Delta/i)).toBeInTheDocument();
  });

  test('renders default source label when meta source is missing', async () => {
    const user = userEvent.setup();
    apiClient.post.mockResolvedValue({ data: {} });
    apiClient.get.mockImplementation((url) => {
      if (url === '/leagues/owners?league_id=7') {
        return Promise.resolve({ data: [] });
      }
      if (url === `/playoffs/bracket?league_id=7&season=${currentSeason}`) {
        return Promise.resolve({
          data: {
            championship: [],
            consolation: [],
            seeding_policy: {
              playoff_consolation: false,
              playoff_qualifiers: null,
              playoff_reseed: false,
              tiebreak_chain: [],
              round_labels: { championship: {} },
            },
            meta: {
              is_partial: false,
              warnings: [],
            },
          },
        });
      }
      if (url === '/playoffs/seasons?league_id=7') {
        return Promise.resolve({ data: [currentSeason] });
      }
      return Promise.reject(new Error(`Unknown URL: ${url}`));
    });

    render(<BracketAccordion leagueId={7} />);

    await user.click(screen.getByText(/playoff bracket/i));

    expect(await screen.findByText(/Bracket Source/i)).toBeInTheDocument();
    expect(screen.getByText(/Live data/i)).toBeInTheDocument();
    expect(screen.queryByText(/Partial Data/i)).not.toBeInTheDocument();
    // settings badges should not appear when values are absent/false
    expect(screen.queryByText(/Team Playoff/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Reseeding/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Consolation Bracket/i)).not.toBeInTheDocument();
  });

  test('renders consolation bracket badge when playoff_consolation is enabled', async () => {
    const user = userEvent.setup();
    apiClient.post.mockResolvedValue({ data: {} });
    apiClient.get.mockImplementation((url) => {
      if (url === '/leagues/owners?league_id=3') {
        return Promise.resolve({ data: [{ id: 1, team_name: 'Alpha' }] });
      }
      if (url === `/playoffs/bracket?league_id=3&season=${currentSeason}`) {
        return Promise.resolve({
          data: {
            championship: [],
            consolation: [],
            seeding_policy: {
              playoff_consolation: true,
              playoff_qualifiers: 6,
              playoff_reseed: false,
              division_winners_top_seeds: false,
              wildcards_by_overall_record: false,
              tiebreak_chain: [],
              round_labels: { championship: {}, consolation: {} },
            },
            meta: { source: 'snapshot', is_partial: false, warnings: [] },
          },
        });
      }
      if (url === '/playoffs/seasons?league_id=3') {
        return Promise.resolve({ data: [currentSeason] });
      }
      return Promise.reject(new Error(`Unknown URL: ${url}`));
    });

    render(<BracketAccordion leagueId={3} />);

    await user.click(screen.getByText(/playoff bracket/i));

    expect(await screen.findByText(/6 Team Playoff/i)).toBeInTheDocument();
    expect(screen.getByText(/Consolation Bracket/i)).toBeInTheDocument();
    expect(screen.queryByText(/Reseeding/i)).not.toBeInTheDocument();
  });

  test('historical-only view waits for an available historical season', async () => {
    const currentSeason = new Date().getUTCFullYear();
    const historicalSeason = currentSeason - 1;
    apiClient.get.mockImplementation((url) => {
      if (url === '/leagues/owners?league_id=22') {
        return Promise.resolve({ data: [] });
      }
      if (url === '/playoffs/seasons?league_id=22') {
        return Promise.resolve({ data: [currentSeason, historicalSeason] });
      }
      if (url === `/playoffs/bracket?league_id=22&season=${historicalSeason}`) {
        return Promise.resolve({
          data: {
            championship: [{ match_id: 'historical_match', round: 1, team_1_id: 1 }],
            consolation: [],
            meta: { source: 'snapshot', is_historical: true, warnings: [] },
          },
        });
      }
      return Promise.reject(new Error(`Unexpected request: ${url}`));
    });

    render(
      <BracketAccordion
        leagueId={22}
        showHistoricalToggle={false}
        historicalOnly
      />
    );

    expect(await screen.findByText(/snapshot/i)).toBeInTheDocument();
    expect(apiClient.get).toHaveBeenCalledWith(
      `/playoffs/bracket?league_id=22&season=${historicalSeason}`
    );
    expect(apiClient.get).not.toHaveBeenCalledWith(
      `/playoffs/bracket?league_id=22&season=${currentSeason}`
    );
    expect(apiClient.post).not.toHaveBeenCalled();
    expect(screen.getByText('Team 1')).toBeInTheDocument();
    expect(apiClient.get).not.toHaveBeenCalledWith('/leagues/owners?league_id=22');
  });

  test('historical-only view does not fall back to the current season when no history exists', async () => {
    const currentSeason = new Date().getUTCFullYear();
    apiClient.get.mockImplementation((url) => {
      if (url === '/leagues/owners?league_id=23') {
        return Promise.resolve({ data: [] });
      }
      if (url === '/playoffs/seasons?league_id=23') {
        return Promise.resolve({ data: [currentSeason] });
      }
      return Promise.reject(new Error(`Unexpected request: ${url}`));
    });

    render(
      <BracketAccordion
        leagueId={23}
        showHistoricalToggle={false}
        historicalOnly
      />
    );

    expect(
      await screen.findByText(/no historical playoff brackets are available/i)
    ).toBeInTheDocument();
    expect(apiClient.get).not.toHaveBeenCalledWith(
      `/playoffs/bracket?league_id=23&season=${currentSeason}`
    );
    expect(apiClient.post).not.toHaveBeenCalled();
  });

  test('does not show a late current response after switching to empty history', async () => {
    const user = userEvent.setup();
    const currentSeason = new Date().getUTCFullYear();
    let resolveCurrent;
    const currentResponse = new Promise((resolve) => {
      resolveCurrent = resolve;
    });
    apiClient.get.mockImplementation((url) => {
      if (url === '/leagues/owners?league_id=25') {
        return Promise.resolve({ data: [] });
      }
      if (url === '/playoffs/seasons?league_id=25') {
        return Promise.resolve({ data: [currentSeason] });
      }
      if (url === `/playoffs/bracket?league_id=25&season=${currentSeason}`) {
        return currentResponse;
      }
      return Promise.reject(new Error(`Unexpected request: ${url}`));
    });

    render(<BracketAccordion leagueId={25} />);
    await user.click(screen.getByRole('button', { name: /see historical/i }));
    expect(await screen.findByText(/no historical playoff brackets are available/i)).toBeInTheDocument();

    await act(async () => {
      resolveCurrent({
        data: {
          championship: [{ match_id: 'current_only', round: 1 }],
          consolation: [],
        },
      });
      await currentResponse;
    });

    expect(screen.queryByText('current_only')).not.toBeInTheDocument();
    expect(apiClient.post).not.toHaveBeenCalled();
  });

  test('generates a missing current bracket only after an explicit request', async () => {
    const user = userEvent.setup();
    const currentSeason = new Date().getUTCFullYear();
    apiClient.get.mockImplementation((url) => {
      if (url === '/leagues/owners?league_id=24') {
        return Promise.resolve({ data: [] });
      }
      if (url === '/playoffs/seasons?league_id=24') {
        return Promise.resolve({ data: [] });
      }
      if (url === `/playoffs/bracket?league_id=24&season=${currentSeason}`) {
        return Promise.reject({ response: { status: 404 } });
      }
      return Promise.reject(new Error(`Unexpected request: ${url}`));
    });
    apiClient.post.mockResolvedValue({ data: { status: 'ok' } });

    render(<BracketAccordion leagueId={24} canGenerate />);

    const generateButton = await screen.findByRole('button', { name: 'Generate bracket' });
    expect(apiClient.post).not.toHaveBeenCalled();
    await user.click(generateButton);

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/playoffs/generate', {
        league_id: 24,
        season: currentSeason,
      });
    });
    expect(apiClient.post).toHaveBeenCalledTimes(1);
  });

  test('allows current bracket generation when loading historical seasons fails', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url.startsWith('/playoffs/seasons?')) {
        return Promise.reject(new Error('Seasons unavailable'));
      }
      if (url.startsWith('/playoffs/bracket?')) {
        return Promise.reject({ response: { status: 404 } });
      }
      return Promise.resolve({ data: [] });
    });
    apiClient.post.mockResolvedValue({ data: {} });

    render(<BracketAccordion leagueId={24} canGenerate />);

    expect(await screen.findByText('Unable to load playoff seasons.')).toBeInTheDocument();
    const generateButton = await screen.findByRole('button', { name: 'Generate bracket' });
    expect(apiClient.post).not.toHaveBeenCalled();
    await user.click(generateButton);
    expect(apiClient.post).toHaveBeenCalledWith('/playoffs/generate', {
      league_id: 24,
      season: currentSeason,
    });

    await user.click(screen.getByRole('button', { name: /see historical/i }));
    expect(screen.queryByText(/no historical playoff brackets are available/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/no bracket data for season/i)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Generate bracket' })).not.toBeInTheDocument();
  });

  test('allows retry after generation fails', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url.startsWith('/playoffs/bracket?')) {
        return Promise.reject({ response: { status: 404 } });
      }
      return Promise.resolve({ data: [] });
    });
    apiClient.post.mockRejectedValue({ response: { data: { detail: 'Not enough owners' } } });

    render(<BracketAccordion leagueId={24} canGenerate />);
    await user.click(await screen.findByRole('button', { name: 'Generate bracket' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Not enough owners');
    expect(screen.getByRole('button', { name: 'Generate bracket' })).toBeEnabled();
  });

  test('does not load the current bracket when generation completes after switching to history', async () => {
    const user = userEvent.setup();
    const currentSeason = new Date().getUTCFullYear();
    let resolveGeneration;
    apiClient.get.mockImplementation((url) => {
      if (url.startsWith('/playoffs/bracket?')) {
        return Promise.reject({ response: { status: 404 } });
      }
      if (url.startsWith('/playoffs/seasons?')) {
        return Promise.resolve({ data: [currentSeason] });
      }
      return Promise.resolve({ data: [] });
    });
    apiClient.post.mockImplementation(() => new Promise((resolve) => {
      resolveGeneration = resolve;
    }));

    render(<BracketAccordion leagueId={24} canGenerate />);
    await user.click(await screen.findByRole('button', { name: 'Generate bracket' }));
    await user.click(screen.getByRole('button', { name: /see historical/i }));
    expect(await screen.findByText(/no historical playoff brackets are available/i)).toBeInTheDocument();
    await act(async () => { resolveGeneration({ data: {} }); });
    expect(apiClient.get.mock.calls.filter(([url]) => url.startsWith('/playoffs/bracket?'))).toHaveLength(1);
  });
});