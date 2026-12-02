// Strip USWDS rules no page uses. Class names are read from the built pages and scripts (responsive prefixes such as
// "desktop:grid-col-7" kept whole); components whose state classes uswds.min.js builds at runtime are kept entirely.
import { PurgeCSS } from 'purgecss';
import { readFileSync, writeFileSync } from 'node:fs';

const OUT = new URL('../mockups-v3/d3/', import.meta.url).pathname;
const css = OUT + 'assets/uswds.css';
const before = readFileSync(css).length;
const [res] = await new PurgeCSS().purge({
  content: [OUT + '**/*.html', OUT + 'assets/site.js', OUT + 'assets/uswds.min.js'],
  css: [css],
  defaultExtractor: (text) => text.match(/[\w:-]+/g) || [],
  safelist: { standard: [/^is-/, /^maplibregl/], greedy: [/usa-(combo-box|nav|accordion|footer|overlay|menu-btn|header|js)/, /is-visible/] },
  keyframes: false,
  fontFace: false,
});
writeFileSync(css, res.css);
console.log(`uswds.css ${Math.round(before / 1024)} KB -> ${Math.round(res.css.length / 1024)} KB`);
