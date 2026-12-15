import os, hmac, httpx
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from mcp.server.fastmcp import FastMCP

API=os.getenv("NIKEOPS_API_URL","http://localhost:8000").rstrip("/")
BACKEND_KEY=os.getenv("AGENT_API_KEY", "nikeops-demo-agent-key-change-me")
MCP_BEARER=os.getenv("MCP_BEARER_TOKEN", "")
if os.getenv("APP_ENV", "development").lower()=="production" and len(MCP_BEARER)<24:
    raise RuntimeError("Set MCP_BEARER_TOKEN (at least 24 characters) in production")

mcp=FastMCP("NikeOps Inventory",stateless_http=True)
@mcp.tool()
async def list_products():
    """List the NikeOps sample product catalog."""
    async with httpx.AsyncClient(timeout=20) as c:
        r=await c.get(API+"/agent/products",headers={"X-API-Key":BACKEND_KEY});r.raise_for_status();return r.json()
@mcp.tool()
async def inventory_summary():
    """Get stock levels and low-stock SKUs."""
    async with httpx.AsyncClient(timeout=20) as c:
        r=await c.get(API+"/agent/dashboard",headers={"X-API-Key":BACKEND_KEY});r.raise_for_status();return r.json()
@mcp.tool()
async def adjust_stock(sku:str,delta:int):
    """Adjust stock for a SKU. Positive adds units; negative removes units."""
    async with httpx.AsyncClient(timeout=20) as c:
        r=await c.post(f"{API}/agent/stock/{sku}",params={"delta":delta},headers={"X-API-Key":BACKEND_KEY});r.raise_for_status();return r.json()

class BearerAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request:Request, call_next):
        # Health checks remain public; all MCP protocol traffic requires a bearer token.
        if request.url.path in ("/health", "/"):
            return await call_next(request)
        supplied=request.headers.get("authorization", "")
        expected="Bearer "+MCP_BEARER
        if not MCP_BEARER or not hmac.compare_digest(supplied, expected):
            return JSONResponse({"error":"Unauthorized MCP client"},status_code=401)
        return await call_next(request)

async def health(request): return JSONResponse({"status":"ok","service":"NikeOps MCP"})

app=mcp.streamable_http_app()
app.routes.append(Route("/health", health, methods=["GET"]))
app.add_middleware(BearerAuthMiddleware)
if __name__=="__main__":
    import uvicorn
    uvicorn.run(app,host="0.0.0.0",port=int(os.getenv("PORT","8001")))
