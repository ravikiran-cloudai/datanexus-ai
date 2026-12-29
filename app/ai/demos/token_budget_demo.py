from app.ai.llm.token_budget import check_token_budget

text  = "Cpaital of India?  "

budget = check_token_budget(text,context_window=50,reserved_output_tokens=10,safety_margin=10,encoding_name="o200k_base")

print(budget)

print("Input tokens:", budget.input_tokens)
print("Maximum input:", budget.max_input_tokens)
print("Remaining tokens:", budget.remaining_tokens)
print("Within budget:", budget.fits)