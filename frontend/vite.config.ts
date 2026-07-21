import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",          // listen on all interfaces so tunnels can reach it
    port: 5180,
    strictPort: true,
    allowedHosts: true,        // accept any Host header (ngrok, cloudflared, localtunnel)
    // Or pin to specific hosts instead:
    //   allowedHosts: [".ngrok-free.dev", ".trycloudflare.com", "your-domain.com"]
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8088",
        changeOrigin: true,
        secure: false,
      },
    },
  },
});
