# NikeOps architecture

```mermaid
flowchart TD
  H[Human Admin / Manager / Analyst] --> UI[React Admin UI on Vercel]
  UI --> API[FastAPI on Render]
  A[External AI Agent] -->|X-API-Key + JSON| API
  MCP[MCP Client] -->|Streamable HTTP + API key| MS[MCP Server on Render]
  MS --> API
  API --> DB[(PostgreSQL on Render)]
  API --> CSV[CSV / XLSX Import and Export]
```

All interfaces use the same backend business logic and database. Local development defaults to SQLite; production should set DATABASE_URL to PostgreSQL.
