
import os
import json
import urllib.request
import urllib.error
from urllib.parse import urlencode

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("NikeOps Inventory MCP")

API_URL = os.getenv("NIKEOPS_API_URL", "http://127.0.0.1:8000")
API_KEY = os.getenv("AGENT_API_KEY", "nikeops-demo-agent-key-change-me")


def call_api(method, path, params=None):
    url = API_URL.rstrip("/") + path

    if params:
        url += "?" + urlencode(params)

    request = urllib.request.Request(
        url,
        method=method,
        headers={
            "X-API-Key": API_KEY,
            "Accept": "application/json"
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8")
        raise RuntimeError(f"Backend error {error.code}: {detail}")

    except urllib.error.URLError as error:
        raise RuntimeError(f"Cannot connect to NikeOps API: {error}")


@mcp.tool()
def get_products():
    """Retrieve all products from the NikeOps sample catalog."""
    return call_api("GET", "/agent/products")


@mcp.tool()
def get_inventory():
    """Retrieve current inventory and stock information."""
    return call_api("GET", "/agent/inventory")


@mcp.tool()
def get_dashboard():
    """Retrieve inventory dashboard metrics and low-stock information."""
    return call_api("GET", "/agent/dashboard")


@mcp.tool()
def update_stock(sku: str, delta: int):
    """Adjust product stock. Only Admin and Inventory Manager roles can update stock."""
    if not sku.strip():
        raise ValueError("SKU cannot be empty")

    if delta == 0:
        raise ValueError("Stock adjustment cannot be zero")

    return call_api(
        "POST",
        f"/agent/stock/{sku}",
        {"delta": delta}
    )


if __name__ == "__main__":
    mcp.settings.host = "127.0.0.1"
    mcp.settings.port = 8001
    mcp.run(transport="streamable-http")
