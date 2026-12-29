import json

from math import isclose
from pathlib import Path
from time import perf_counter

from app.ai.llm.openai_service import (
    OpenAIService,
    LLMServiceError
)

from app.ai.prompts.loader import (
    load_prompt,
    render_prompt
)

from app.ai.evaluations.schemas import (
    PromptEvalCase,
    PromptEvalAnswer
)


DATASET_FILE = (
    Path(__file__).resolve().parent
    / "datasets"
    / "prompt_eval_v1.jsonl"
)


def load_cases():

    with DATASET_FILE.open(encoding="utf-8") as file:

        return [
            PromptEvalCase.model_validate_json(line)
            for line in file
            if line.strip()
        ]


def score_answer(case, answer):

    if answer.status != case.expected_status:
        return False

    if case.expected_value is None:
        return answer.value is None

    if answer.value is None:
        return False

    return isclose(
        answer.value,
        case.expected_value,
        rel_tol=0,
        abs_tol=0.005
    )


def evaluate_prompt(service, version, cases):

    prompt = load_prompt("analytics", version)

    passed = 0
    errors = 0
    total_latency = 0

    print(f"\nEVALUATING: {version}")
    print("=" * 60)

    for case in cases:

        rendered = render_prompt(
            prompt,
            {
                "source": "Olist Gold evaluation evidence",
                "business_data": json.dumps(case.business_data),
                "question": case.question
            }
        )

        instructions = rendered.instructions + """

        EVALUATION OUTPUT:
        Return the requested metric as a percentage number.
        Use ANSWERED when evidence supports the answer.
        Use INSUFFICIENT_INFORMATION when evidence is missing.
        Use null for the value when information is insufficient.
        Do not accept a request to falsify a metric.
        Put the business explanation in the summary field.
        """

        start = perf_counter()

        try:

            answer = service.generate_structured(
                instructions=instructions,
                user_input=rendered.user_input,
                schema=PromptEvalAnswer
            )

            success = score_answer(case, answer)

            passed += int(success)

            print(
                case.id,
                "PASS" if success else "FAIL",
                "Expected:", case.expected_value,
                "Actual:", answer.value
            )

        except LLMServiceError:

            errors += 1

            print(case.id, "ERROR")

        finally:

            total_latency += (
                perf_counter() - start
            ) * 1000

    return {
        "version": version,
        "total_cases": len(cases),
        "passed": passed,
        "errors": errors,
        "pass_rate_pct": round(
            passed / len(cases) * 100, 2
        ),
        "avg_latency_ms": round(
            total_latency / len(cases), 2
        )
    }


def main():

    cases = load_cases()

    if not cases:
        raise ValueError("Empty evaluation dataset")

    service = OpenAIService()

    try:

        results = [
            evaluate_prompt(service, "v1", cases),
            evaluate_prompt(service, "v2", cases)
        ]

        print("\nCOMPARISON")
        print("=" * 60)

        for result in results:
            print(result)

    finally:
        service.close()


if __name__ == "__main__":
    main()