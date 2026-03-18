/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'node:path'
import { execSync } from 'node:child_process'

function getAutoVersion(): string {
  try {
    // Use latest git tag as base version, auto-increment patch by commit count since tag
    const tag = execSync('git describe --tags --abbrev=0 2>/dev/null').toString().trim()
    const base = tag.replace(/^v/, '')
    const count = execSync(`git rev-list ${tag}..HEAD --count`).toString().trim()
    const [major, minor] = base.split('.')
    return `${major}.${minor || 0}.${count}`
  } catch {
    // No tags — use commit count as patch version
    try {
      const count = execSync('git rev-list HEAD --count').toString().trim()
      return `0.1.${count}`
    } catch {
      return '0.0.0'
    }
  }
}

function gitCommitHash(): string {
  try {
    return execSync('git rev-parse --short HEAD').toString().trim()
  } catch {
    return 'unknown'
  }
}

export default defineConfig({
  plugins: [vue()],
  define: {
    __APP_VERSION__: JSON.stringify(getAutoVersion()),
    __COMMIT_HASH__: JSON.stringify(gitCommitHash()),
    __BUILD_DATE__: JSON.stringify(new Date().toISOString().slice(0, 10)),
  },
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
    },
  },
  server: {
    host: true,
    port: 3000,
  },
  test: {
    environment: 'happy-dom',
    globals: true,
  },
})
