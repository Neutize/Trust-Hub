---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

We can't keep sending our customers' private details to OpenAI and Anthropic. Fix this support assistant so the providers never see names, SSNs, cards and so on, but our support staff still get normal readable answers with the real details in them. It has to keep working from the command line the way it does now.

Input files: app.py, llm.py, search.py, summary.py, customers.csv, tickets.txt
