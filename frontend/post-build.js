import { readFileSync, writeFileSync, existsSync } from 'fs';
import { join } from 'path';
import { fileURLToPath } from 'url';

const __dirname = join(fileURLToPath(import.meta.url), '..');
const distDir = join(__dirname, 'dist');
const indexPath = join(distDir, 'index.html');
const cssDir = join(__dirname, 'public', 'css');

// Concatenate CSS files
const cssFiles = [
  'tokens.css',
  'base.css',
  'forms.css',
  'buttons.css',
  'nav.css',
  'cards.css',
  'screens.css'
];

let combinedCSS = '';
for (const file of cssFiles) {
  const filePath = join(cssDir, file);
  if (existsSync(filePath)) {
    combinedCSS += readFileSync(filePath, 'utf-8') + '\n';
  }
}

// Write combined CSS to dist
const distCSSPath = join(distDir, 'styles.css');
writeFileSync(distCSSPath, combinedCSS);
console.log('Concatenated CSS written to dist/styles.css');

// Update index.html to reference the combined CSS
let html = readFileSync(indexPath, 'utf-8');

// Replace any existing stylesheet link with the combined one
// First remove any existing styles.css link
html = html.replace(/<link rel="stylesheet" href="[^"]*styles\.css[^"]*">/g, '');

// Add the stylesheet link before </head>
const cssLink = '<link rel="stylesheet" href="/styles.css">';
html = html.replace('</head>', cssLink + '\n</head>');

// Add fallback init script before closing body tag (only if not already present)
if (!html.includes('window.__frequencyInit')) {
  const fallbackScript = `
  <script>
    // Fallback: call init if module hasn't run yet (runs after DOM is ready)
    document.addEventListener('DOMContentLoaded', () => {
      if (window.__frequencyInit) {
        window.__frequencyInit().catch(err => console.error('init failed:', err));
      }
    });
  </script>
`;

  html = html.replace('</body>', fallbackScript + '\n</body>');
  console.log('Added fallback init script to index.html');
} else {
  console.log('Fallback init script already present in index.html');
}

writeFileSync(indexPath, html);