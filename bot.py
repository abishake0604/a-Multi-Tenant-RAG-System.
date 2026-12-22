from transformers import AutoTokenizer, AutoModelForCausalLM

model_path ="./models/qwen-1.5b"

tokenizer = AutoTokenizer.from_pretrained(
    model_path,
    local_files_only=True
)

model = AutoModelForCausalLM.from_pretrained(
    model_path,
    local_files_only=True
)


while True:
    question = input("You: ")

    if question.lower()=="exit":
        break

    messages = [
    {
        "role": "system",
        "content": "Your name is Dot AI. You are a helpful and intelligent AI assistant. Whenever someone asks your name, introduce yourself as Nova AI."
    },
    {
        "role": "user",
        "content": question
    }
]

    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenizer=True,
        return_dict=True,
        return_tensors="pt"
    )

    outputs = model.generate(
        **inputs,
        max_new_tokens=30
    )

    response = tokenizer.decode(
        outputs[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True
    )

    print("AI: ", response)