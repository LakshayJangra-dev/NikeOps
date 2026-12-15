# Verification checklist

Run backend tests from `backend/` after installing requirements:

```bash
pytest -q
```

Before public submission, manually verify:

- [ ] Admin, Inventory Manager and Analyst login.
- [ ] Analyst cannot create, update, delete, import or run write prompts (expect 403).
- [ ] Inventory Manager can create/update/import but cannot delete (expect 403).
- [ ] Admin can create, update and delete products.
- [ ] CSV and XLSX imports update existing SKUs and create new SKUs.
- [ ] CSV and XLSX exports open correctly in spreadsheet software.
- [ ] Prompt read, stock update, create, delete (Admin only), and export workflows.
- [ ] Prompt import endpoint accepts CSV/XLSX and returns an import count.
- [ ] Agent API rejects missing/invalid API keys and applies `AGENT_ROLE` write restrictions.
- [ ] MCP endpoint rejects missing/invalid `MCP_BEARER_TOKEN` and works with MCP Inspector using a valid bearer token.
- [ ] Run `alembic upgrade head` against an empty database and confirm `python -m app.seed` inserts demo data.
- [ ] Verify Vercel frontend origin, Render backend URL, PostgreSQL persistence, and hosting-assigned ports.
- [ ] Record the required five-minute walkthrough and add public deployment/repository/video links to README.

A successful syntax check is not a substitute for these runtime and deployment checks.
