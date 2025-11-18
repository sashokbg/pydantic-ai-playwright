import asyncio
import dataclasses
import os
import subprocess
from pathlib import Path

from dotenv import load_dotenv
from gitingest import ingest_async
from pydantic_ai import Agent, RunContext
from pydantic_ai.models.openai import OpenAIChatModelSettings

load_dotenv()

MAX_RETRIES = 3


US_DIR = Path(__file__).parent / "user_stories"

@dataclasses.dataclass
class CoderDeps:
    trace_file: Path
    number_retries = 0
    us_name: str


coder = Agent(
    'openai:gpt-5-mini',
    deps_type=CoderDeps,
    model_settings=OpenAIChatModelSettings(openai_reasoning_effort="medium")
)


@coder.system_prompt()
def system_prompt():
    return """
You are a coding agent. Your job is to write a Playwright test for the provided User Story.
You need to base yourself on the provided playwright traces.
You need to first save the test file using the provided tool.
"""


@coder.instructions()
async def load_traces(ctx: RunContext[CoderDeps]):
    summary, tree, app_content = await ingest_async("https://github.com/sashokbg/kata-take-six/tree/solution/src")

    with open(ctx.deps.trace_file, mode="r", encoding="utf-8") as f:
        with open(US_DIR / ctx.deps.us_name, mode="r", encoding="utf-8") as us_file:
            us_content = us_file.read()
            content = f.read()
            return f"""
Generate a complete Playwright Javascript test based on this US and Playwright traces.

User Story:
===============================================

{us_content}

Traces file content:
===============================================

{content}

Application sources:
===============================================

{app_content}
"""


@coder.tool
async def save_test(ctx: RunContext[CoderDeps], code: str):
    """
    Call this function to save and persist the test you have written as a file.

    Args:
        code: The complete Javascript source code for the test

    Returns:
        The result of the test execution (output or error messages)
    """
    # Create tests directory if it doesn't exist
    tests_dir = Path("tests")
    tests_dir.mkdir(exist_ok=True)

    # Generate a test filename
    test_file = tests_dir / f"{ctx.deps.us_name}.spec.js"

    # Write the test code to file
    try:
        with open(test_file, mode="w", encoding="utf-8") as f:
            f.write(code)
            ctx.deps.test_file = test_file
    except Exception as e:
        return f"Error writing test file: {str(e)}"


@coder.tool
async def run_test(ctx: RunContext[CoderDeps]) -> str:
    """
    Execute the test and get its result as well as stdout / stderr
    :return: The test result
    """
    print(f"Running test. Try {ctx.deps.number_retries} of {MAX_RETRIES}")

    if ctx.deps.number_retries >= MAX_RETRIES:
        raise RuntimeError("Too many retries. Test failed !")

    result = subprocess.run(
        ["npx", "playwright", "test", f"{ctx.deps.us_name}.spec.js", "--config=playwright.config.js"],
        capture_output=True,
        text=True,
        timeout=60
    )

    output = f"=== Test Execution Results ===\n"
    output += f"Exit Code: {result.returncode}\n\n"
    output += f"STDOUT:\n{result.stdout}\n\n"

    if result.stderr:
        output += f"STDERR:\n{result.stderr}\n\n"

    if result.returncode == 0:
        output += "✅ Test passed successfully!"
    else:
        output += "❌ Test failed. Please review the errors above and fix the code."
        ctx.deps.number_retries += 1

    return output


async def main():
    traces_parent_dir = Path("traces").resolve()

    for traces_dir in os.listdir(traces_parent_dir):
        for file in os.listdir(traces_parent_dir / traces_dir):
            if file.endswith(".stacks"):
                deps = CoderDeps(trace_file=Path(traces_parent_dir / traces_dir / file), us_name=traces_dir)

                result = await coder.run(
                    deps=deps
                )

                print("\n" + "=" * 60)
                print("FINAL RESULT")
                print("=" * 60)
                print(result.output)
                # await run_test(RunContext(deps=deps, model=coder.model, usage=RunUsage()))


if __name__ == "__main__":
    asyncio.run(main())
