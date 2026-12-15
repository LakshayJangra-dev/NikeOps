# NikeOps — Agentic E-Commerce Admin & Inventory

NikeOps is an assessment demo for a Nike-inspired D2C operations workspace. Product names are public-reference examples; inventory and sales figures are simulated and are **not Nike internal data**.

## Stack

- **Frontend:** React + Vite
- **Backend:** FastAPI + SQLAlchemy
- **Database:** PostgreSQL (SQLite for local development)
- **Human Authentication:** JWT with Admin, Inventory Manager and Analyst roles
- **Agent APIs:** JSON REST endpoints with API-key authentication and configurable agent role
- **MCP:** Python MCP SDK using Streamable HTTP with separate bearer-token client authentication
- **Imports/Exports:** CSV and XLSX

## Local Setup

### 1. Backend Setup

Open a terminal in the project root:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy the environment example:

```powershell
Copy-Item .env.example .env
```

Update the secrets and database configuration in `.env`.

### 2. Database Initialization

From the `backend` directory, apply migrations:

```powershell
alembic upgrade head
```

Seed sample users and products:

```powershell
python -m app.seed
```

### 3. Start Backend

```powershell
uvicorn app.main:app --reload --port 8000
```

Backend API documentation:

`http://localhost:8000/docs`

### 4. Frontend Setup

Open another terminal in the project root:

```powershell
cd frontend
npm install
```

Copy the frontend environment example:

```powershell
Copy-Item .env.example .env
```

Start the frontend:

```powershell
npm run dev
```

The frontend will normally be available at:

`http://localhost:5173`

### 5. MCP Server Setup

Open another terminal in the project root:

```powershell
cd mcp-server
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Configure the MCP environment variables using `.env.example`:

- `APP_ENV`
- `NIKEOPS_API_URL`
- `AGENT_API_KEY`
- `MCP_BEARER_TOKEN`
- `PORT`

Start the MCP server:

```powershell
python server.py
```

Default MCP server port: `8001`.

The MCP protocol endpoint is `/mcp`.

## Demo Users

After seeding, the local demo credentials are:

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin@12345` |
| Inventory Manager | `manager` | `Manager@12345` |
| Analyst | `analyst` | `Analyst@12345` |

**Important:** These credentials are for local assessment demonstrations only. Change all demo passwords before deployment.

## Prompt-Based Operations

The application supports a deliberately narrow, explicit command grammar for inventory operations. It is not a general-purpose LLM agent.

Example commands:

- `show products`
- `show low stock products`
- `set stock NK001 to 20`
- `add product sku=NK009 name=Example Runner category=Shoes price=5999 stock=10`
- `delete product NK009` (Admin only)
- `export products csv`
- `export products xlsx`

File imports can also be triggered through:

`POST /prompt/import`

Prompt commands follow the authenticated user's role permissions.

## Agent JSON API

Agent endpoints use API-key authentication.

Send the following HTTP header:

```http
X-API-Key: <AGENT_API_KEY>
```

Available endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/agent/products` | Retrieve product catalog |
| GET | `/agent/inventory` | Retrieve inventory information |
| GET | `/agent/dashboard` | Retrieve dashboard summary |
| POST | `/agent/stock/{sku}?delta=5` | Adjust product stock |

Agent permissions are controlled through `AGENT_ROLE`.

- **Admin:** Read and write operations.
- **Inventory Manager:** Read and permitted stock updates.
- **Analyst:** Read-only access.

Unauthorized or invalid API keys return HTTP `401`. Analyst write attempts return HTTP `403`.

## MCP Integration

NikeOps provides an authenticated MCP server using the Python MCP SDK and Streamable HTTP transport.

MCP clients must send:

```http
Authorization: Bearer <MCP_BEARER_TOKEN>
```

The MCP server uses a separate backend `AGENT_API_KEY` for authenticated communication with the FastAPI backend.

These credentials serve different purposes and must not be reused.

### Available MCP Tools

1. `list_products` — Retrieve the product catalog.
2. `inventory_summary` — Retrieve inventory totals and low-stock information.
3. `adjust_stock` — Adjust stock for a specified SKU, subject to backend role permissions.

### MCP Security

- Missing or invalid MCP bearer tokens return HTTP `401`.
- Backend agent authentication is independently enforced.
- Analyst agents cannot perform stock updates.
- `/health` is publicly accessible for hosting health checks.

The MCP server can be tested locally or through MCP Inspector after deployment.

## Deployment

### Frontend — Vercel

- Deploy the `frontend` directory.
- Configure `VITE_API_URL` with the deployed FastAPI backend URL.
- Set the production frontend origin in backend `CORS_ORIGINS`.

### Backend — Render

- Create a Render Web Service.
- Set the Root Directory to `backend`.
- Configure the PostgreSQL database connection.
- Add the required environment variables.
- Use the following start command, provided that the Alembic migration directory is present:

```bash
alembic upgrade head && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### Database

Use managed PostgreSQL for production.

Configure:

`DATABASE_URL`

### MCP Server — Render

- Create a separate Render Web Service.
- Set the Root Directory to `mcp-server`.
- Configure the following environment variables:

```env
APP_ENV=production
NIKEOPS_API_URL=https://YOUR-RENDER-BACKEND.onrender.com
AGENT_API_KEY=your-backend-agent-api-key
MCP_BEARER_TOKEN=your-separate-mcp-client-token
PORT=8001
```

Start command:

```bash
python server.py
```

Use strong, unique secrets for production. Never commit `.env` files or production credentials to GitHub.

## Before Submission

- [ ] Verify backend database initialization and migrations.
- [ ] Verify login for Admin, Inventory Manager and Analyst.
- [ ] Verify role-based product and inventory permissions.
- [ ] Verify Analyst write requests return HTTP `403`.
- [ ] Verify missing and invalid agent API keys return HTTP `401`.
- [ ] Verify missing and invalid MCP bearer tokens return HTTP `401`.
- [ ] Test CSV and XLSX imports.
- [ ] Test CSV and XLSX exports.
- [ ] Test all three MCP tools.
- [ ] Verify frontend and backend deployment.
- [ ] Record the required demonstration video.
- [ ] Add the live deployment URLs below.

## Live Deployment URLs

- **Frontend:** To be added
- **Backend API:** To be added
- **MCP Server:** To be added
- **GitHub Repository:** To be added

## Documentation

- `docs/architecture.md` — System architecture and integration flow.
- `docs/auth-rbac.md` — Authentication and role-based access control.
- `docs/setup-prompt.md` — Reusable brand setup workflow.