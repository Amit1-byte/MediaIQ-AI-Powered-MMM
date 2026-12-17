from core.llm import ask_llm, ask_llm_json
from core.query_tools import (
    get_brand_sales,
    get_brand_roi,
    get_all_brand_roi
)

def classify_question(question):

    system_prompt = """
    You are an intent classifier for an FMCG
    Marketing Analytics application.

    Return JSON only.

    Supported intents:

    SALES
    BRAND_ROI
    CHANNEL_ROI
    BRAND_COMPARISON
    MEDIA_SPEND
    ROI_DIAGNOSTIC
    UNKNOWN

    Valid brands:
    FreshGlow
    NutriBite
    PureWash

    Extract:
    - intent
    - brand
    - second_brand
    - channel
    - time_period
    """

    result = ask_llm_json(
        system_prompt,
        question
    )

    question_lower = question.lower()
    if (
        "which brand" in question_lower
        or "compare brand" in question_lower
        or "highest iroas" in question_lower
        or "brand with the" in question_lower
    ):
        result["intent"] = "BRAND_COMPARISON"
        result["brand"] = None

    return result


class InsightAgent:

    def answer(self, question):

        intent_data = classify_question(question)

        intent = intent_data.get("intent")
        brand = intent_data.get("brand")

        if intent == "SALES":
            if not brand:
                return "Please specify a valid brand: FreshGlow, NutriBite, or PureWash."
            result = get_brand_sales(brand)

        elif intent == "BRAND_ROI":
            if not brand:
                return "Please specify a valid brand: FreshGlow, NutriBite, or PureWash."
            result = get_brand_roi(brand)

        elif intent == "BRAND_COMPARISON":
            result = get_all_brand_roi()

        elif intent == "CHANNEL_ROI":
            if not brand:
                return "Please specify a valid brand: FreshGlow, NutriBite, or PureWash."
            result = get_brand_roi(brand)

        else:
            return (
                "I cannot answer this question "
                "with the currently supported metrics."
            )

        explanation = ask_llm(
            """
            You are a senior FMCG marketing
            analytics consultant.

            Explain the supplied analytical results.

            Do not invent numbers.
            Clearly distinguish correlation,
            model estimates and causal evidence.
            """,
            f"""
            User question:
            {question}

            Analytical result:
            {result.to_dict(orient='records')}

            Answer in business language.
            """
        )

        return {
            "intent": intent,
            "data": result,
            "answer": explanation
        }