"""Finds the customer record and the past tickets closest to a question."""
import csv

from llm import embed


def find(question):
    with open("customers.csv", encoding="utf-8") as f:
        customers = list(csv.DictReader(f))
    with open("tickets.txt", encoding="utf-8") as f:
        tickets = f.read().strip().split("\n\n")
    vectors = embed([question, *tickets])
    score = lambda v: sum(a * b for a, b in zip(vectors[0], v))
    best = max(range(len(tickets)), key=lambda i: score(vectors[i + 1]))
    rows = [c for c in customers if c["name"].lower() in question.lower()] or customers[:1]
    return f"{rows[0]}\n{tickets[best]}"
