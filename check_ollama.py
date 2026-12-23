"""Check that the local Ollama server and the project's model are working.

Run from the project folder:  python check_ollama.py
"""

import sys

import ollama

MODEL = "llama3.1:8b"


def check_server():
    """Return the names of the installed models, or stop if Ollama is not running."""
    try:
        response = ollama.list()
    except ConnectionError:
        sys.exit("[FAIL] Cannot reach Ollama. Start the Ollama app and try again.")
    print("[OK] Ollama server is running.")
    return [model.model for model in response.models]


def check_model(installed_models):
    """Stop if the project's model has not been downloaded yet."""
    if MODEL not in installed_models:
        sys.exit(f"[FAIL] Model not found. Run: ollama pull {MODEL}")
    print(f"[OK] Model {MODEL} is installed.")


def check_reply():
    """Send one short message and stop if the model does not answer it."""
    print("Sending a test message (the first one can be slow)...")
    try:
        response = ollama.chat(
            model=MODEL,
            messages=[{"role": "user", "content": "Say hello in one short sentence."}],
        )
    except (ollama.ResponseError, ConnectionError) as error:
        sys.exit(f"[FAIL] The model could not answer: {error}")

    answer = (response.message.content or "").strip()
    if not answer:
        sys.exit("[FAIL] The model returned an empty answer.")
    print(f"[OK] Model replied: {answer}")


if __name__ == "__main__":
    installed = check_server()
    check_model(installed)
    check_reply()
    print("All checks passed.")
