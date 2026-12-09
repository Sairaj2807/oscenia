import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
// In development and preview the site and the API are not on one origin, as they are in production
// (nginx sends /api/ to the backend), so send /api/ to a locally running API.
const api = { '/api': { target: process.env.API_ORIGIN || 'http://127.0.0.1:8000', changeOrigin: false } }

export default defineConfig({
  plugins: [react()],
  server: { proxy: api },
  preview: { proxy: api },
})
