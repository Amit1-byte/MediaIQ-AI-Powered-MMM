from core.llm import ask_llm, ask_llm_json
from core.query_tools import (
    get_brand_sales,
    get_brand_roi,
    get_all_brand_roi,
    get_brand_media_spend,
    get_brand_revenue_history,
    get_highest_revenue_brand,
    get_channel_contribution,
)

def classify_question(question):
    question_lower = (question or "").lower()
    valid_brands = {
        "freshglow": "FreshGlow",
        "nutribite": "NutriBite",
        "purewash": "PureWash",
    }
    brand = next(
        (name for key, name in valid_brands.items() if key in question_lower),
        None,
    )

    if "highest revenue" in question_lower:
        intent = "HIGHEST_REVENUE"
    elif "media spend" in question_lower or "total spend" in question_lower:
        intent = "MEDIA_SPEND"
    elif "compare" in question_lower:
        intent = "BRAND_COMPARISON"
    elif "which brand" in question_lower and "highest" in question_lower:
        intent = "BRAND_COMPARISON"
    elif "highest" in question_lower and ("contribution" in question_lower):
        intent = "CHANNEL_CONTRIBUTION"
    elif "highest" in question_lower and ("roi" in question_lower or "iroas" in question_lower):
        intent = "CHANNEL_ROI"
    elif "revenue" in question_lower or "sales" in question_lower:
        intent = "SALES"
    elif "roi" in question_lower or "declined" in question_lower or "why" in question_lower:
        intent = "ROI_DIAGNOSTIC"
    else:
        intent = "UNKNOWN"

    if brand is None and "which brand" not in question_lower:
        second_brand = None
    else:
        second_brand = None
    return {
        "intent": intent,
        "brand": brand,
        "second_brand": second_brand,
        "channel": None,
        "time_period": None,
    }


def classify_question_with_llm(question):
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
        try:
            intent_data = classify_question_with_llm(question)
        except Exception:
            intent_data = classify_question(question)

        intent = intent_data.get("intent")
        brand = intent_data.get("brand")

        if intent == "SALES":
            if not brand:
                return "Please specify a valid brand: FreshGlow, NutriBite, or PureWash."
            result = get_brand_revenue_history(brand)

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

        elif intent == "CHANNEL_CONTRIBUTION":
            if not brand:
                return "Please specify a valid brand: FreshGlow, NutriBite, or PureWash."
            result = get_channel_contribution(brand)

        elif intent == "MEDIA_SPEND":
            if not brand:
                return "Please specify a valid brand: FreshGlow, NutriBite, or PureWash."
            result = get_brand_media_spend(brand)

        elif intent == "HIGHEST_REVENUE":
            result = get_highest_revenue_brand()

        elif intent == "ROI_DIAGNOSTIC":
            if not brand:
                return "Please specify a valid brand: FreshGlow, NutriBite, or PureWash."
            result = get_brand_roi(brand)

        else:
            return (
                "I cannot answer this question "
                "with the currently supported metrics."
            )
        if result is None or getattr(result, "empty", False):
            return "No data or model results are currently available for this question."

        explanation = None
        try:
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
        except Exception:
            explanation = (
                "Deterministic query result. iROAS and contribution values "
                "are model estimates and do not establish causal proof."
            )

        return {
            "intent": intent,
            "data": result,
            "answer": explanation
        }