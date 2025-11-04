import asyncio
import dataclasses
import json

from dotenv import load_dotenv
from fastmcp import Client
from pydantic import Field
from pydantic_ai import Agent
from pydantic_ai.mcp import load_mcp_servers

load_dotenv()
tool_server = load_mcp_servers(
    config_path="mcp.json"
)

with open("mcp_remote.json") as f:
    config = json.load(f)

client = Client(config)


@dataclasses.dataclass()
class TestOutput:
    is_ok: bool
    description: str = Field(description="Describe the outcome of the executed test")


agent = Agent(
    'openai:gpt-5-mini',
    toolsets=tool_server,
    output_type=TestOutput
)


@agent.instructions()
def load_us():
    with open("us.txt", mode="r", encoding="utf-8") as f:
        return f.read()


@agent.system_prompt()
def system_prompt():
    return "Your job is to use playwright tools to run the scenario described by the user inside the browser in non-headless mode. Url is https://google.com"


async def main():
    # result = await agent.run()
    # print(f"Result is:\n", result.response.text)

    async with client:
        await client.ping()
        tools = await client.list_tools()

        print("Tools: ", tools)

        # await client.call_tool("browser_install", {})
        await client.call_tool("browser_navigate", {"url":"https://google.com"})


if __name__ == "__main__":
    asyncio.run(main())
