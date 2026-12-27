// Rend en SVG chaque fichier .mmd d'un dossier, avec Chromium (Playwright).
// Usage : node render_diagrams.mjs <dossier>
// `mermaid` et `playwright` se résolvent depuis le répertoire de travail, puis NODE_PATH.
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import process from 'node:process';

const require = createRequire(path.join(process.cwd(), 'package.json'));
const { chromium } = require('playwright');

const THEME = {
  primaryColor: '#f1f2f3', primaryBorderColor: '#0a5cfe', primaryTextColor: '#212223',
  lineColor: '#515253', edgeLabelBackground: '#f1f2f3',
  fontFamily: 'Figtree, sans-serif', dropShadow: 'none',
};

const folder = process.argv[2];
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  await page.setContent('<div></div>');
  await page.addScriptTag({ path: require.resolve('mermaid/dist/mermaid.min.js') });
  await page.evaluate(
    (theme) => mermaid.initialize({ startOnLoad: false, theme: 'base', look: 'classic', themeVariables: theme }),
    THEME,
  );
  for (const file of fs.readdirSync(folder).filter((name) => name.endsWith('.mmd'))) {
    const name = path.basename(file, '.mmd');
    const code = fs.readFileSync(path.join(folder, file), 'utf8');
    const svg = await page.evaluate(
      async ([id, source]) => (await mermaid.render(id, source)).svg,
      ['schema-' + name, code],
    );
    fs.writeFileSync(path.join(folder, name + '.svg'), svg);
  }
} finally {
  await browser.close();
}
