import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // No Docker Desktop do Windows o bind mount não repassa eventos de arquivo; polling garante o hot reload.
    watch: { usePolling: true, interval: 300 },
  },
})
