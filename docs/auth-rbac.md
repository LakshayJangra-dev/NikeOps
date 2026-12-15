# Authentication and RBAC

## Human users
- Login: `POST /auth/login`; protected REST routes require `Authorization: Bearer <JWT>`.
- Roles: Admin, Inventory Manager, Analyst.
- Admin: read catalog/dashboard; create/update products; delete products; import files; use prompt commands.
- Inventory Manager: read catalog/dashboard; create/update products and stock; import files; use non-destructive prompt commands.
- Analyst: read-only catalog, sales and dashboard.

## Agent identity
- Agent REST routes require `X-API-Key`. Set a unique high-entropy `AGENT_API_KEY`.
- `AGENT_ROLE` scopes the agent identity to one of the same three roles. Analysts can read but cannot adjust stock.
- Do not expose the backend agent key in a browser application.

## MCP client authentication
- MCP HTTP requests require `Authorization: Bearer <MCP_BEARER_TOKEN>` at the MCP server.
- The MCP server separately uses `AGENT_API_KEY` for its server-to-backend calls. These are different secrets and must not be reused.
- `/health` is public for hosting health checks; MCP protocol traffic is protected.

## Deployment checklist
- Set `APP_ENV=production`, strong `JWT_SECRET`, `AGENT_API_KEY`, and `MCP_BEARER_TOKEN`.
- Set exact frontend origins in `CORS_ORIGINS`; do not use `*` with credentials.
- Change demo passwords before exposing the service.
- Rotate any credential that was ever committed or shared.
