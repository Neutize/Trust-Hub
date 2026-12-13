# Test documents

500 invented documents with 2,180 labelled sensitive values. Some in every set hold only
look-alikes, such as order numbers and part numbers.

| Set | Documents | Values | Use |
|---|---|---|---|
| `set_a.json` | 120 | 419 | Practice: benefits, courts, hospitals, bank chat, payroll, purchasing, developer text |
| `set_b.json` | 120 | 390 | An earlier exam, for a first version of the patterns. Now practice |
| `set_c.json` | 80 | 439 | Practice: SSNs, cards, passports, banking, birth dates, customers, vendors, legal |
| `set_d.json` | 80 | 429 | The same subjects. An earlier exam, now practice |
| `set_e.json` | 100 | 503 | **The exam.** The same subjects. Written after the patterns were improved on A, C and D. Run again after later fixes that its results did not prompt: 497 of 503 each time with name lists |

They were written by a separate AI agent that was not shown Trust Vault's code or patterns, then
checked by script. That agent knew which subjects to cover. Labels are one author's judgement and
have not been reviewed by a second person.

If you use set E to improve a pattern, it stops being a fair test: add new documents instead.

Nobody in these files is real. `<join>` marks where an invented key was split, so that secret
scanners do not report it. The benchmark removes the marker.
