import argparse

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.ai.prompts.loader import load_prompt, render_prompt

from app.ai.tools.registry import ToolRegistry
from app.ai.tools.executor import ToolExecutor

from app.ai.tools.analytics_duckdb_tools import (
    register_analytics_tools
)

from app.ai.tools.langchain_adapter import (
    build_langchain_tools
)

from app.ai.workflows.analytics_graph import (
    build_analytics_graph
)

from app.ai.tools.postgres_tools import (
    register_postgres_tools
)


def main():

    load_dotenv()

    parser = argparse.ArgumentParser()

    parser.add_argument("--gold-run-id", required=True)
    parser.add_argument("--question", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--max-llm-calls", type=int, default=5)
    parser.add_argument("--max-tool-calls", type=int, default=10)

    args = parser.parse_args()

    registry = ToolRegistry()

    register_postgres_tools(registry)

    register_analytics_tools(
        registry,
        gold_run_id=args.gold_run_id
    )

    executor = ToolExecutor(registry)

    permissions = frozenset({
        "orders:read",
        "analytics:read"
    })

    tools = build_langchain_tools(
        registry,
        executor,
        permissions
    )

    print("AVAILABLE TOOLS:")

    for tool in tools:
        print(tool.name)

    model = ChatOpenAI(
        model=args.model,
        use_responses_api=True,
        store=False,
        include=["reasoning.encrypted_content"],
        timeout=60,
        max_retries=2,
        max_tokens=2000
    )

    graph = build_analytics_graph(
            model,
            tools,
            max_llm_calls=args.max_llm_calls,
            max_tool_calls=args.max_tool_calls )

    prompt = load_prompt("tool_calling")

    rendered = render_prompt(
        prompt,
        variables={"question": args.question}
    )

    result = graph.invoke(
        {
            "messages": [
                SystemMessage(content=rendered.instructions),
                HumanMessage(content=rendered.user_input)
            ],
            "llm_calls": 0,
            "tool_calls": 0,
            "executed_nodes": [],
            "status": "STARTED"
        },
        config={"recursion_limit": 24, "max_concurrency": 2}
    )

    print("\nTOOL CALLS BY ROUND:")

    round_number = 0

    for message in result["messages"]:

        if isinstance(message, AIMessage):

            round_number += 1

            for call in message.tool_calls:

                print(
                    f"Round={round_number} "
                    f"Tool={call['name']}"
                )

    print("\nMESSAGE FLOW:")

    for message in result["messages"]:
        print(type(message).__name__)

    print("\nFINAL AI RESPONSE:")
    print(result["messages"][-1].text)

    print("\nEXECUTION SUMMARY:")
    print("STATUS:", result["status"])
    print("LLM CALLS:", result["llm_calls"])
    print("TOOL CALLS:", result["tool_calls"])
    print("EXECUTED NODES:", result["executed_nodes"])
    print("PROMPT VERSION:", rendered.version)

if __name__ == "__main__":
    main()