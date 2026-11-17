/**
 * Assemble a standalone report .html file from the shared template, styles
 * and charts code. Mirrors render_html(offline=True) in build_report.py.
 *
 * The extension's own copy of Plotly is written into the file, so the saved
 * report works offline and never loads code from another site.
 */

export function standaloneHtml({ template, css, js, plotly, data }) {
  if (!plotly) throw new Error('standaloneHtml needs the Plotly library text');
  const pieces = {
    TITLE: `Schedule Luck ${data.league.year}`,
    // Keep a stray '</script' in the library from ending its block early
    PLOTLY: `<script>${plotly.replaceAll('</script', '<\\/script')}</script>`,
    CSS: css,
    JS: js,
    // Keep '</script>' inside strings from closing the data block early
    DATA: JSON.stringify(data).replaceAll('</', '<\\/'),
  };
  // One pass, so text inside one piece is never mistaken for a placeholder
  return template.replace(/__(TITLE|PLOTLY|CSS|JS|DATA)__/g, (_, key) => pieces[key]);
}
