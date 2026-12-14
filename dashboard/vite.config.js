import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development the web app runs on :5173 and sends /api calls to the FastAPI backend on :8000.
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
