import asyncio
import dataclasses
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv
from pydantic_ai import Agent, RunContext
from pydantic_ai.models.openai import OpenAIChatModelSettings

load_dotenv()


@dataclasses.dataclass
class CoderDeps:
    traces_file: str


coder = Agent(
    'openai:gpt-5-mini',
    deps_type=CoderDeps,
    model_settings=OpenAIChatModelSettings(openai_reasoning_effort="medium")
)


@coder.system_prompt()
def system_prompt():
    return """
    You are a coding agent. Your job is to write a Playwright test in Javascript using the provided traces.
    """


@coder.instructions()
def load_traces(ctx: RunContext[CoderDeps]):
    try:
        with open(ctx.deps.traces_file, mode="r", encoding="utf-8") as f:
            content = f.read()
            return f"""
            Traces file content:
            
            {content}
            
            Generate a complete Playwright Javascript test based on these traces.
            """
    except FileNotFoundError:
        return f"Error: Traces file '{ctx.deps.traces_file}' not found."


@coder.tool
async def run_test(ctx: RunContext[CoderDeps], code: str) -> str:
    """
    Call this function to run the test you have written and get feedback if it works.

    Args:
        code: The complete Javascript source code for the test

    Returns:
        The result of the test execution (output or error messages)
    """
    # Create tests directory if it doesn't exist
    tests_dir = Path("tests")
    tests_dir.mkdir(exist_ok=True)

    # Generate a test filename
    trace_name = Path(ctx.deps.traces_file).stem
    test_file = tests_dir / f"test_{trace_name}.spec.js"

    # Write the test code to file
    try:
        with open(test_file, mode="w", encoding="utf-8") as f:
            f.write(code)
    except Exception as e:
        return f"Error writing test file: {str(e)}"

    # # Run the test using pytest
    # try:
    #     result = subprocess.run(
    #         [sys.executable, "-m", "pytest", str(test_file), "-v", "--tb=short"],
    #         capture_output=True,
    #         text=True,
    #         timeout=60
    #     )
    #
    #     output = f"=== Test Execution Results ===\n"
    #     output += f"Exit Code: {result.returncode}\n\n"
    #     output += f"STDOUT:\n{result.stdout}\n\n"
    #
    #     if result.stderr:
    #         output += f"STDERR:\n{result.stderr}\n\n"
    #
    #     if result.returncode == 0:
    #         output += "✅ Test passed successfully!"
    #     else:
    #         output += "❌ Test failed. Please review the errors above and fix the code."

        return "OK"

    except subprocess.TimeoutExpired:
        return "Error: Test execution timed out after 60 seconds."
    except Exception as e:
        return f"Error running test: {str(e)}\n\nMake sure pytest and playwright are installed:\n  pip install pytest playwright\n  playwright install"


async def main():
    deps = CoderDeps("test-results/traces/trace-1763300605086.trace")

    result = await coder.run(
        "Generate and run a Playwright test based on the provided traces.",
        deps=deps
    )

    print("\n" + "=" * 60)
    print("FINAL RESULT")
    print("=" * 60)
    print(result.data)


if __name__ == "__main__":
    asyncio.run(main())
