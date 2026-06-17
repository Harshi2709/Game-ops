# Game Ops Dashboard - Frontend

React dashboard for the Game Ops System.

## Features

- 🏆 **Leaderboard**: Global and region-specific rankings
- 🚩 **Flagged Players**: Review queue with clear/ban actions
- 🎮 **Matchmaking**: Visualize current matchmaking groups
- 📤 **Upload**: CSV bulk upload + single match submission form
- 📊 **Event Stats**: Real-time event metrics

## Tech Stack

- React 18
- Vite 5
- Vanilla CSS (no framework dependencies)

## Setup

```bash
cd frontend
npm install
npm run dev
```

Runs at `http://localhost:3000`

## Development

### Available Scripts

- `npm run dev` - Start dev server with HMR
- `npm run build` - Build for production
- `npm run preview` - Preview production build

### API Proxy

Vite is configured to proxy `/api/*` requests to `http://localhost:8000` (the FastAPI backend).

See `vite.config.js`:
```js
server: {
  proxy: {
    '/api': {
      target: 'http://localhost:8000',
      changeOrigin: true
    }
  }
}
```

## Components

### `App.jsx`
- Main container
- Tab navigation
- Event stats header

### `Leaderboard.jsx`
- Region selector (Global, India, SEA, Europe, NA, LATAM, ME)
- Ranked player table
- Auto-refresh every 60s

### `FlaggedPlayers.jsx`
- Review queue (FIFO or anomaly-score ordered)
- Clear/Ban actions per flagged match
- Auto-refresh every 30s

### `Matchmaking.jsx`
- Grid of matchmaking group cards
- Cross-region warning indicators
- Auto-refresh every 15s

### `Upload.jsx`
- CSV bulk upload
- Single match submission form
- Result feedback

## Styling

Uses vanilla CSS with a dark gaming theme:
- Color scheme: Dark blue/purple with cyan accents
- Responsive grid layouts
- Smooth transitions

No CSS framework used to keep bundle size minimal.

## Build for Production

```bash
npm run build
```

Outputs to `dist/` directory. Serve with any static file server.

## Notes

- No state management library (useState/useEffect sufficient for this scope)
- No routing library (single-page with tab switching)
- Minimal dependencies (React + React-DOM only)
- No authentication UI (prototype scope)
