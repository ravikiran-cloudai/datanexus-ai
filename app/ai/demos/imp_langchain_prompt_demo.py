from langchain_core.prompts import PromptTemplate


template = PromptTemplate.from_template(
    """
    BUSINESS DATA:
    {business_data}

    CUSTOMER QUESTION:
    {question}
    """
)

result = template.format(
    business_data="Total orders: 99441",
    question="How many orders do we have?"
)

print(result)