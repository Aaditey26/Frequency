import { readFileSync, writeFileSync } from 'fs';
import { join } from 'path';
import { fileURLToPath } from 'url';

const __dirname = join(fileURLToPath(import.meta.url), '..');
const distDir = join(__dirname, 'dist');
const indexPath = join(distDir, 'index.html');

let html = readFileSync(indexPath, 'utf-8');

// Add fallback init script before closing body tag
const fallbackScript = `
  <script>
    // Fallback: call init if module hasn't run yet
    if (window.__frequencyInit) {
      window.__frequencyInit().catch(err => console.error('init failed:', err));
    }
  </script>
`;

html = html.replace('</body>', fallbackScript + '\n</body>');

writeFileSync(indexPath, html);
console.log('Added fallback init script to index.html');