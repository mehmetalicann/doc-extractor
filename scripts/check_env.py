"""Minimal environment check for local Ollama inference."""

from ollama import chat


def main() -> None:
    """Send a single deterministic prompt to verify local GPU inference."""
    response = chat(
        model="qwen2.5:7b",
        messages=[
            {"role": "system", "content": "Reply in one short Turkish sentence."},
            {"role": "user", "content": "Kuantizasyon neden VRAM tasarrufu sağlar?"},
        ],
        options={"temperature": 0, "num_ctx": 4096},
    )
    print(f"Model: {response.model}")
    print(f"Reply: {response.message.content}")


if __name__ == "__main__":
    main()
