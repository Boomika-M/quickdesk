# QuickDesk front end

React with Vite, React Router and CSS Modules. It talks to the QuickDesk API in
`../backend`. See the main README in the project root for the full setup.

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # production build in dist/
npm run lint
```

The API address comes from `VITE_API_URL` (see `.env.example`); the default is
`http://127.0.0.1:8000`.
