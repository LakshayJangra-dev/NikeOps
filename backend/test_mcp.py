
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    headers = {
        "Authorization": "Bearer nikeops-client-secret-2026-demo"
    }

    async with streamablehttp_client(
        "http://127.0.0.1:8001/mcp",
        headers=headers
    ) as (read_stream, write_stream, _):

        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            tools = await session.list_tools()

            print("\nAVAILABLE ORIGINAL MCP TOOLS:")
            for tool in tools.tools:
                print("-", tool.name)

            print("\nINVENTORY SUMMARY TEST:")
            result = await session.call_tool(
                "inventory_summary",
                arguments={}
            )

            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

            print("\nANALYST WRITE-PERMISSION TEST:")
            result = await session.call_tool(
                "adjust_stock",
                arguments={"sku": "NK001", "delta": 1}
            )

            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

            print("Is error:", result.isError)

if __name__ == "__main__":
    asyncio.run(main())
