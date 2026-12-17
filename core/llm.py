import json

import ollama


MODEL = "qwen2.5:1.5b"


def ask_llm(system_prompt, user_prompt):
	response = ollama.chat(
		model=MODEL,
		messages=[
			{"role": "system", "content": system_prompt},
			{"role": "user", "content": user_prompt},
		],
		options={"temperature": 0},
	)

	return response["message"]["content"]


def ask_llm_json(system_prompt, user_prompt):
	response = ollama.chat(
		model=MODEL,
		messages=[
			{"role": "system", "content": system_prompt},
			{"role": "user", "content": user_prompt},
		],
		format="json",
		options={"temperature": 0},
	)

	return json.loads(response["message"]["content"])
