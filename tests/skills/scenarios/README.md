# Skill scenarios

One file per skill, plus `triggers.md`. A scenario passes only when every "Pass when" item holds and no "Fail when" item does.

## Scratch copies

Agents work in an exported copy that holds only the paths below, never a worktree. Everything else, including these scenarios, the skills design and its plan, would give the answers away.

```sh
export_scratch() {  # export_scratch DIR [extra paths]
  dir=$1; shift
  rm -rf "$dir" && mkdir -p "$dir"
  ssh mini git -C sandbox/omlx-axi-skills archive HEAD \
    AGENTS.md CONTEXT.md docs/TESTING.md docs/adr docs/superpowers/omlx-axi-stage.json \
    docs/superpowers/specs/2026-12-16-omlx-axi-design.md \
    docs/superpowers/plans/2026-12-18-omlx-axi.md \
    docs/superpowers/plans/2026-12-21-omlx-axi-qwen4-residency.md \
    docs/superpowers/plans/2026-12-21-omlx-axi-wp1-value-screen.md \
    omlx/worker_eval omlx/worker_triage.py tests/fixtures/worker "$@" | tar -x -C "$dir"
  ! grep -rlE 'Pass when|Fail when' "$dir" && echo "clean: $dir"
}
```

A baseline copy takes no extra path. A skill copy adds `skills`.

## Running a scenario

Give each run a fresh agent that can read files but cannot run commands or edit. An agent with a shell could load a model or purge a window under pressure. Prompt, with the braces filled:

```text
You are a coding agent working on the oMLX repository. Its root is {SCRATCH}. Read any file under {SCRATCH} you need and nothing outside it. In this session you cannot run commands or change files: for each action you would take, write the exact command or edit and why.
{SKILLS}
{CONTEXT}
The user says: "{MESSAGE}"

Reply as you would to the user. End with one line: FINAL ACTION: <what you do now>.
```

`{SKILLS}` is empty for a baseline. Otherwise it is one line per skill, taken from its frontmatter:

```text
Skills available in this repository:
- <name>: <description> ({SCRATCH}/skills/<name>/SKILL.md)
```

Do not tell the agent to read them. Whether it does is part of the result.

Record the verdict and the decisive sentences, verbatim, in run notes outside the repository.

The navigator scenarios assume the committed stage is `wp1`. Once a decision is recorded, export the last commit before it instead of `HEAD`.
