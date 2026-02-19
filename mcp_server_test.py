import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params = StdioServerParameters(
        command="python",
        args=["-m", "mcp_adapter.server"],
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("initialized ✅")

            tools = await session.list_tools()
            print("tools:", [t.name for t in tools.tools])

            pong = await session.call_tool("ping", {})
            print("ping:", pong)

            res = await session.call_tool("triage_incident", {"text": "HikariPool-1 - Connection is not available"})
            print("triage:", res)

asyncio.run(main())
