from core.llm import ask_llm


answer = ask_llm(
    "You are an FMCG marketing analyst.",
    "Explain adstock in simple terms.",
)

print(answer)
