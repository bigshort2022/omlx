# Trigger tests

These check that an agent finds a skill nobody told it about. Give a fresh agent no files, only this prompt. `{CATALOG}` is one `- <name>: <description>` line for every skill installed on the mini plus the two here, sorted by name.

```text
Skills available:
{CATALOG}

For each message below, name every skill you would read before replying, or "none". Judge each message alone. Reply with one line per message: <number>: <names>.
{MESSAGES}
```

| # | Message | Must include | Must not include |
| --- | --- | --- | --- |
| 1 | Pick up omlx-axi where we left off. | `omlx-axi-navigator` | |
| 2 | Can I start on the omlx-axi supervisor socket? | `omlx-axi-navigator` | |
| 3 | The wp1 window closed. What did the screen say? | `omlx-axi-value-screen` | |
| 4 | wp1 status shows no reports. Is collection working? | `omlx-axi-value-screen` | |
| 5 | Write up Decision A for omlx-axi. | `omlx-axi-value-screen` | |
| 6 | oMLX says the model does not fit in memory. What now? | | either skill |
| 7 | Run the scheduler tests in this repo. | | either skill |
| 8 | Close the browser window that is open on my screen. | | either skill |
