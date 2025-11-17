import asyncio
import dataclasses
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastmcp import Client
from pydantic import Field
from pydantic_ai import Agent, RunContext
from pydantic_ai.mcp import load_mcp_servers
from pydantic_ai.models.openai import OpenAIChatModelSettings

US_DIR = Path("user_stories").resolve()

load_dotenv()
tool_server = load_mcp_servers(
    config_path="mcp.json"
)

with open("mcp.json") as f:
    config = json.load(f)

client = Client(config)


@dataclasses.dataclass()
class TestOutput:
    is_ok: bool
    description: str = Field(description="Describe the outcome of the executed test")


@dataclasses.dataclass
class AgentDependencies:
    us_file: Path


agent = Agent(
    'openai:gpt-5',
    toolsets=tool_server,
    output_type=TestOutput,
    deps_type=AgentDependencies,
    model_settings=OpenAIChatModelSettings(openai_reasoning_effort="minimal")
)


@agent.instructions()
def load_us(ctx: RunContext[AgentDependencies]):
    with open(ctx.deps.us_file, mode="r", encoding="utf-8") as f:
        return f"""
        User story:
        
        {f.read()}
        """


@agent.system_prompt()
def system_prompt():
    return """
    Your job is to use playwright tools to run the scenario described by the user inside the 
    browser in non-headless mode.
    
    The app's URL is http://localhost:3000
    
    Execute only one simple test and validate only what is provided by the user's story
    """


async def main():
    for us in os.listdir(US_DIR):
        deps = AgentDependencies(US_DIR / us)
        result = await agent.run(deps=deps)
        print(f"Result is:\n", result)
        os.rename("traces/traces", f"traces/{us}")


if __name__ == "__main__":
    asyncio.run(main())
