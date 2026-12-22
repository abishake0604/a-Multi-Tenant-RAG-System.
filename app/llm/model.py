
from pathlib import Path

import torch

torch.set_num_threads(4)
torch.set_num_interop_threads(2)
from transformers import AutoTokenizer, AutoModelForCausalLM


BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = BASE_DIR / "models" / "qwen-1.5b"


tokenizer = None
model = None


def load_llm():

    global tokenizer, model

    if tokenizer is None or model is None:

        tokenizer = AutoTokenizer.from_pretrained(
            str(MODEL_PATH),
            local_files_only=True
        )

        model = AutoModelForCausalLM.from_pretrained(
            str(MODEL_PATH),
            local_files_only=True
        )

        model.to("cpu")

        model.eval()

    return tokenizer, model


def generate_response(messages, max_new_tokens=150):

    tokenizer, model = load_llm()

    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        add_special_tokens=False
    )

    with torch.inference_mode():

        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False
        )

    generated_tokens = outputs[
        0, inputs["input_ids"].shape[1]:
    ]

    response = tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True
    )

    return response.strip()
