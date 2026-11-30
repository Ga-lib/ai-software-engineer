"""
Documentation Agent -- writes developer-facing documentation for the generated
code and tests. This is the final agent in the pipeline.
"""

from app.core.llm import run_llm
from app.prompts.documentation_prompt import DOCUMENTATION_SYSTEM_PROMPT

TEMPERATURE = 0.3


async def run_documentation_agent(
    user_prompt: str, generated_code: str, test_results: str, test_report: str = ""
) -> str:
    """Returns the generated documentation as Markdown text."""
    combined_input = (
        f"Original request:\n{user_prompt}\n\n"
        f"Generated code:\n{generated_code}\n\n"
        f"Generated tests:\n{test_results}"
    )
    if test_report:
        combined_input += f"\n\nTest run result:\n{test_report}"
    return await run_llm("documentation", DOCUMENTATION_SYSTEM_PROMPT, combined_input, TEMPERATURE)
