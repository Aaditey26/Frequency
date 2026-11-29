import { defineConfig } from 'vite'
import { copyFileSync, existsSync, mkdirSync, readdirSync } from 'fs'
import { join } from 'path'

export default defineConfig({
  root: 'src',
  publicDir: '../public',
  base: '/static/',
  build: {
    outDir: '../dist',
    emptyOutDir: true,
    modulePreload: false,
    minify: 'esbuild',
    esbuild: {
      drop: [],
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/auth': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  plugins: [
    {
      name: 'copy-to-fastapi-static',
      closeBundle() {
        const srcDir = join(__dirname, 'dist')
        const destDir = join(__dirname, '..', 'freq_app', 'static')
        if (existsSync(srcDir)) {
          if (!existsSync(destDir)) mkdirSync(destDir, { recursive: true })
          copyRecursive(srcDir, destDir)
        }
      },
    },
  ],
})

function copyRecursive(src, dest) {
  const entries = readdirSync(src, { withFileTypes: true })
  for (const entry of entries) {
    const srcPath = join(src, entry.name)
    const destPath = join(dest, entry.name)
    if (entry.isDirectory()) {
      if (!existsSync(destPath)) mkdirSync(destPath, { recursive: true })
      copyRecursive(srcPath, destPath)
    } else {
      copyFileSync(srcPath, destPath)
    }
  }
}