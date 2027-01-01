import argparse
import logging

from app.ai.llm.openai_service import OpenAIService
from app.ai.llm.tool_call_loop import run_tool_loop

from app.ai.prompts.loader import (
    load_prompt,
    render_prompt
)

from app.ai.tools.registry import ToolRegistry
from app.ai.tools.executor import ToolExecutor

from app.ai.tools.postgres_tools import (
    register_postgres_tools
)

from app.ai.tools.analytics_duckdb_tools import (
    register_analytics_tools
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--gold-run-id",
        required=True
    )

    parser.add_argument(
        "--question",
        required=True
    )

    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    # 1. Initialize existing OpenAI service
    service = OpenAIService()

    try:

        # 2. Register all business tools
        registry = ToolRegistry()

        register_postgres_tools(registry)

        register_analytics_tools(
            registry,
            gold_run_id=args.gold_run_id
        )

        # 3. Initialize executor
        executor = ToolExecutor(registry)

        # Simulated permissions for local demo
        permissions = frozenset({
            "orders:read",
            "analytics:read"
        })

        # 4. Load versioned prompt
        prompt = load_prompt("tool_calling")

        rendered = render_prompt(
            prompt,
            {"question": args.question}
        )

        # 5. Display available authorized tools
        print("AVAILABLE TOOLS:")

        for tool in registry.get_authorized_definitions(
            permissions
        ):
            print(tool["name"])

        # 6. Run LLM tool loop
        answer = run_tool_loop(
            client=service.client,
            model=service.config.model,
            registry=registry,
            executor=executor,
            question=rendered.user_input,
            instructions=rendered.instructions,
            user_permissions=permissions,
            max_llm_calls=5,
            max_tool_calls=10,
            max_output_tokens=service.config.max_output_tokens
        )

        print("\nQUESTION:")
        print(args.question)

        print("\nFINAL AI RESPONSE:")
        print(answer)

    finally:
        service.close()


if __name__ == "__main__":
    main()