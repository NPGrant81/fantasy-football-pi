import mermaid from 'mermaid';

describe('Mermaid dependency compatibility', () => {
  it('renders existing flowchart syntax with the real browser SVG renderer', () => {
    mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
    cy.then(() => mermaid.render(
      'dependency-compatibility',
      'graph TD\n  A[Refresh started] --> B[Refresh validated]'
    )).then(({ svg }) => {
      expect(svg).to.contain('<svg');
      expect(svg).to.contain('Refresh validated');
    });
  });
});
