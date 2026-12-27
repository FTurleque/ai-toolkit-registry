// Rend en SVG chaque fichier .mmd d'un dossier, avec Chromium (Playwright).
// Usage : node render_diagrams.js <mermaid.min.js> <dossier>
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const THEME = {
  primaryColor: '#f1f2f3', primaryBorderColor: '#0a5cfe', primaryTextColor: '#212223',
  lineColor: '#515253', edgeLabelBackground: '#f1f2f3',
  fontFamily: 'Figtree, sans-serif', dropShadow: 'none',
};

async function main([library, folder]) {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.setContent('<div></div>');
    await page.addScriptTag({ path: library });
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
}

main(process.argv.slice(2)).catch((error) => {
  console.error(error);
  process.exit(1);
});
