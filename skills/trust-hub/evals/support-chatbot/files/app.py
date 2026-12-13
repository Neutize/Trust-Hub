"""Customer support assistant. Run: python app.py "question" ["next question" ...]"""
import logging
import sys

import search
import summary
from llm import chat_stream

logging.basicConfig(filename="app.log", level=logging.INFO)
SYSTEM = "You are a support assistant for Corwen Fibre. Use the customer record to answer."


def main(questions):
    history = []
    for question in questions:
        record = search.find(question)
        history.append({"role": "user", "content": f"Record:\n{record}\n\nQuestion: {question}"})
        logging.info("prompt: %s", history[-1]["content"])
        answer = ""
        for piece in chat_stream(SYSTEM, history):
            print(piece, end="", flush=True)
            answer += piece
        print()
        history.append({"role": "assistant", "content": answer})
    summary.save(history)


if __name__ == "__main__":
    main(sys.argv[1:] or ["What did Odalys Ferreira-Quint last complain about?"])
