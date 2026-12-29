from app.ai.llm.openai_service import OpenAIService

instructions = """ 
    ROLE:
        - You are a DataNexus AI e-commerce analytics specialist.

    TASK:
        - Analyze delivery performance and explain the results in simple business language.

    CONSTRAINTS:
        - Use only the supplied data.
        - Never invent statistics.
        - Do not assume causes without evidence.
        - If information is missing, say No data avilable.

    OUTPUTFORMAT:
        - Business summary in detail
        - Key metrics
        - Observations

    """

user_input = """ 
    BUSINESS DATA:
        - Total orders: 99441
        - Delivered orders: 96478
        - Canceled orders: 625
        - Delivery rate: 97.02%
        - Cancellation rate: 0.63%

    QUESTION:
        - How is our delivery performance?
        - how about sales report for 2027?

    """
    

def main():

    service = OpenAIService()

    result = service.generate(instructions,user_input)
    print(result.text)
    print("\nAI MODEL:")
    print("Model:", result.model)

    print("\nTOKEN USAGE:")
    print("Input tokens:", result.input_tokens)
    print("Output tokens:", result.output_tokens)
    print("Total tokens:", result.total_tokens)
    
    print("\nPERFORMANCE:")
    print("Latency MS:", result.latency_ms)
    

if __name__ == "__main__":
    main()