describe('Playoff bracket navigation', () => {
  const currentSeason = new Date().getUTCFullYear();
  const historicalSeason = currentSeason - 1;
  const bracket = {
    championship: [
      { match_id: 'saved_final', round: 1, team_1_id: 5, team_2_id: 6 },
    ],
    consolation: [],
    meta: { source: 'snapshot', is_partial: false, warnings: [] },
  };

  beforeEach(() => {
    cy.intercept('GET', '**/advisor/status', { body: { enabled: false } });
    cy.intercept('POST', '**/analytics/visit', { body: { ok: true } });
    cy.intercept('GET', '**/draft/seasons*', { body: [] });
    cy.intercept('GET', '**/auth/me*', {
      body: { user_id: 5, username: 'owner', is_commissioner: true, league_id: 1 },
    });
    cy.intercept('GET', '**/leagues/1', {
      body: { id: 1, name: 'Test League', draft_status: 'INACTIVE' },
    });
    cy.intercept('GET', '**/leagues/1/settings', { body: { draft_year: currentSeason } });
    cy.intercept('GET', '**/leagues/owners*', {
      body: [{ id: 5, team_name: 'Alpha' }, { id: 6, team_name: 'Beta' }],
    });
    cy.intercept('POST', '**/playoffs/generate', { statusCode: 500 }).as('generate');
  });

  function visit(path) {
    cy.visit(path, {
      onBeforeLoad(win) {
        win.localStorage.setItem('user_id', '5');
        win.localStorage.setItem('fantasyLeagueId', '1');
      },
    });
  }

  it('only reads a populated current bracket', () => {
    cy.intercept('GET', '**/playoffs/seasons*', { body: [currentSeason] });
    cy.intercept('GET', `**/playoffs/bracket?league_id=1&season=${currentSeason}`, {
      body: bracket,
    }).as('bracket');

    visit('/playoffs');
    cy.wait('@bracket');
    cy.contains('saved_final').should('be.visible');
    cy.get('@generate.all').should('have.length', 0);
  });

  it('does not request the current bracket when history is empty', () => {
    cy.intercept('GET', '**/playoffs/seasons*', { body: [currentSeason] }).as('seasons');
    cy.intercept('GET', '**/playoffs/bracket*', { body: bracket }).as('bracket');

    visit('/league-history/season-records');
    cy.wait('@seasons');
    cy.contains('No historical playoff brackets are available.').should('be.visible');
    cy.get('@bracket.all').should('have.length', 0);
    cy.get('@generate.all').should('have.length', 0);
  });

  it('loads the selected historical season without current bracket requests', () => {
    cy.intercept('GET', '**/playoffs/seasons*', {
      body: [currentSeason, historicalSeason],
    });
    cy.intercept('GET', '**/playoffs/bracket*', (req) => {
      expect(Number(req.query.season)).to.equal(historicalSeason);
      req.reply({ body: bracket });
    }).as('bracket');

    visit('/league-history/season-records');
    cy.wait('@bracket');
    cy.contains('saved_final').should('be.visible');
    cy.get('@generate.all').should('have.length', 0);
  });
});
