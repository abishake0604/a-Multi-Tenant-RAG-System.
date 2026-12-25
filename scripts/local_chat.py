"""Chat with a local Qwen model, without Gemini or company documents.

Needs the model in models/qwen-1.5b. Run: uv run python -m scripts.local_chat
"""
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from app.config import MODELS_DIR

MODEL_PATH = str(MODELS_DIR / "qwen-1.5b")
SYSTEM_PROMPT = "Your name is Dot AI. You are a helpful and intelligent AI assistant."


def main():
    torch.set_num_threads(4)
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(MODEL_PATH, local_files_only=True)
    model.eval()

    while (question := input("You: ")).strip().lower() != "exit":
        inputs = tokenizer.apply_chat_template(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ],
            add_generation_prompt=True,
            return_dict=True,
            return_tensors="pt",
        )
        with torch.inference_mode():
            outputs = model.generate(**inputs, max_new_tokens=150, do_sample=False)

        answer = outputs[0, inputs["input_ids"].shape[1]:]
        print("AI:", tokenizer.decode(answer, skip_special_tokens=True).strip())


if __name__ == "__main__":
    main()
