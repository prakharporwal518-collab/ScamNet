# ScamNet web app

React (Vite) app with four tabs: **Scan a message**, **Live phone feed**, **Golden Hour Rescue** and **Fraud-ring graph**.

- The built app is in `dist/` and is served by the backend at http://localhost:8000, so Node.js is only needed to change it.
- Development: `npm install`, then `npm run dev` (http://localhost:5173; `/api` calls go to the backend on port 8000).
- After changes: `npm run build` to update `dist/`.
- `http://localhost:8000/#rescue` opens Golden Hour Rescue directly (the phone app links here).
