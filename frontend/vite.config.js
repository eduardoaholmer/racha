import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'

const manifest = {
  name: 'Racha — finanças a dois',
  short_name: 'Racha',
  description: 'Contas da casa divididas, extrato importado e conciliado, assistente em português.',
  lang: 'pt-BR',
  start_url: '/',
  scope: '/',
  display: 'standalone',
  orientation: 'portrait',
  background_color: '#0D0F12',
  theme_color: '#0D0F12',
  categories: ['finance', 'productivity'],
  icons: [
    { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
    { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
    { src: '/icons/maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
  ],
  shortcuts: [
    { name: 'Lançar despesa', short_name: 'Lançar', url: '/?lancar=1', icons: [{ src: '/icons/icon-192.png', sizes: '192x192' }] },
    { name: 'Importar extrato', short_name: 'Importar', url: '/importar', icons: [{ src: '/icons/icon-192.png', sizes: '192x192' }] },
  ],
  // Android: "Compartilhar → Racha" a partir do app do banco entrega o arquivo de extrato aqui.
  share_target: {
    action: '/compartilhar',
    method: 'POST',
    enctype: 'multipart/form-data',
    params: {
      files: [{ name: 'arquivo', accept: ['.ofx', '.csv', 'text/csv', 'application/x-ofx', 'application/ofx'] }],
    },
  },
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      strategies: 'injectManifest',
      srcDir: 'src',
      filename: 'sw.js',
      registerType: 'prompt',
      injectRegister: false,
      manifest,
      injectManifest: { globPatterns: ['**/*.{js,css,html,svg,png,woff2}'] },
      devOptions: { enabled: true, type: 'module' },
    }),
  ],
  server: {
    // No Docker Desktop do Windows o bind mount não repassa eventos de arquivo; polling garante o hot reload.
    watch: { usePolling: true, interval: 300 },
  },
  test: { environment: 'node' },
})
