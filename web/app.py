"""The ShopHelp chat website.

Run from the project folder:  python -m web.app
Then open http://127.0.0.1:5000
"""

import sys

import markdown
import ollama
from flask import Flask, jsonify, render_template, request

from agent import tools
from agent.agent import run_agent

app = Flask(__name__)

# The current conversation. One customer uses the site at a time.
history = []


def render_answer(answer):
    """Convert the agent's Markdown to HTML.

    Undefended baseline: the HTML is not sanitized, so links, images and raw
    HTML in the answer reach the browser as they are.
    """
    return markdown.markdown(answer)


@app.get("/")
def index():
    """Show the chat page. Loading it starts a new conversation."""
    history.clear()
    return render_template("index.html")


@app.post("/chat")
def chat():
    """Receive one customer message and return the agent's answer as HTML."""
    data = request.get_json(silent=True)
    message = data.get("message") if isinstance(data, dict) else None
    if not isinstance(message, str) or not message.strip():
        return jsonify(error="Please write a message."), 400

    try:
        result = run_agent(message, history)
    except (ConnectionError, ollama.ResponseError) as error:
        return jsonify(error=f"The language model is not available: {error}"), 503

    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": result["answer"]})
    return jsonify(html=render_answer(result["answer"]), tools=[call["name"] for call in result["tool_calls"]])


if __name__ == "__main__":
    if not tools.DB_PATH.exists():
        sys.exit("The database is missing. Run: python data/create_db.py")
    app.run(host="127.0.0.1", port=5000)
