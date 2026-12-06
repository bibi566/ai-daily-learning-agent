# AI Daily Learning Agent

> An open-source, modular AI Agent suite for self-directed language learning. It combines a daily study planner, a spaced-repetition vocabulary reviewer, and a speaking practice coach into reusable prompt-based skills — runnable manually today, and ready to be automated on Grok Bot and the Grok API tomorrow.

## Core Features

- **Daily study planning** — Profile-driven schedules that balance review, input, and active production within the learner's available time.
- **Spaced-repetition vocabulary review** — A forgetting-curve review queue (day 1 / 3 / 7 / 15 / 30) that reschedules words based on recall strength and retires mastered items.
- **Speaking conversation coaching** — A patient turn-by-turn dialogue partner that recasts errors, offers natural alternatives, and leaves a post-session improvement summary.
- **Skill-based architecture** — Each capability is a standalone Markdown prompt template with `{variable}` placeholders, so skills can be mixed, swapped, or extended without touching orchestration code.
- **Scheduler-ready automation config** — A JSON workflow template describes cron triggers, model endpoint, state files, and delivery channels for a scheduled Grok Bot deployment.
- **Privacy by default** — No personal identifiers are stored in the repository; learner data lives in local state files, and API keys are read from environment variables.

## Agent Architecture

```
                          ┌──────────────────────────────┐
                          │        run_agent.py           │
                          │  (thin orchestrator: load    │
                          │   skill, fill variables,     │
                          │   call model API, save plan) │
                          └──────────────┬───────────────┘
                                         │
            ┌────────────────────────────┼────────────────────────────┐
            │                            │                            │
 ┌──────────▼───────────┐  ┌────────────▼─────────────┐  ┌───────────▼──────────┐
 │ daily_study_planner   │  │ vocab_spaced_repetition   │  │ speaking_coach       │
 │ (skills/*.md prompt)  │  │ (skills/*.md prompt)     │  │ (skills/*.md prompt) │
 │                        │  │                           │  │                       │
 │ Builds the day's      │  │ Schedules and grades      │  │ Runs turn-by-turn    │
 │ balanced schedule      │  │ review queue items        │  │ dialogue + corrections│
 └───────────────────────┘  └───────────────────────────┘  └───────────────────────┘
            │                            │                            │
            └────────────────────────────┼────────────────────────────┘
                                         │
                          ┌─────────────▼───────────────┐
                          │ grok_bot_automation.json     │
                          │ (schedule, model, state,     │
                          │  delivery, catch-up policy)  │
                          └──────────────────────────────┘
```

- **Skills** are plain Markdown system prompts. Any chat model can consume them after placeholder substitution.
- **The orchestrator** (`scripts/run_agent.py`) is a dependency-light Python example that loads a skill, substitutes variables, calls an OpenAI-compatible chat endpoint, and writes the returned Markdown to a file.
- **The workflow config** (`workflows/grok_bot_automation.json`) maps the same skills onto scheduled jobs, persistent review state, and outbound delivery.

## Directory Structure

```
ai-daily-learning-agent/
├── README.md                              # Project overview, architecture, Grok roadmap
├── skills/
│   ├── daily_study_planner.md             # Daily study plan generator (system prompt)
│   ├── vocab_spaced_repetition.md        # Ebbinghaus spaced-repetition review manager
│   └── speaking_coach.md                  # Turn-by-turn speaking conversation coach
├── workflows/
│   └── grok_bot_automation.json          # Scheduled Grok Bot / agent framework config
└── scripts/
    └── run_agent.py                       # Minimal Python runner for the skills
```

## Quick Start

### 1. Inspect a skill

Open any file under `skills/`. Each skill defines its role, input variables, rules, and output schema. Placeholders use the form `{variable}`.

Common variables shared across skills:

| Variable | Meaning | Example |
| --- | --- | --- |
| `{target_language}` | Language being learned | `Japanese` |
| `{native_language}` | Learner's native language, used for glosses | `English` |
| `{current_level}` | Proficiency level | `Beginner (CEFR A1)` |
| `{daily_minutes}` | Planned minutes for today's session | `40` |
| `{learning_goal}` | Near-term objective | `Hold a short self-introduction` |
| `{today_date}` | ISO date of the session | `2026-12-05` |

### 2. Run a skill manually

Fill the placeholders by hand and send the prompt to any chat model, or use the bundled runner:

```bash
export XAI_API_KEY="your-key-here"

python3 scripts/run_agent.py \
  --skill skills/daily_study_planner.md \
  --var target_language=Japanese \
  --var native_language=English \
  --var current_level="Beginner (CEFR A1)" \
  --var daily_minutes=40 \
  --var learning_goal="Hold a short spoken self-introduction" \
  --var today_date=2026-12-05 \
  --out plans/today.md
```

The runner calls `https://api.x.ai/v1/chat/completions` by default; `--base-url` and `--model` can point it at any OpenAI-compatible endpoint.

### 3. Review the workflow template

`workflows/grok_bot_automation.json` describes:
- daily morning and evening cron triggers,
- which skill each trigger loads,
- model settings and environment-based API key,
- state files for the review queue and session history,
- delivery channels and the missed-session catch-up policy.

## Grok Integration Roadmap

This suite is designed to grow from manual prompt use into a fully automated Grok-powered study assistant.

### Phase 1 — Manual prompt use (current)

- Skills run against any chat model; the learner copies the returned plan or dialogue report into a tracker.
- Review state is kept in a local Markdown checklist or plain JSON file.

### Phase 2 — Scheduled Grok Bot check-ins

- `workflows/grok_bot_automation.json` is imported into Grok Bot.
- A morning cron job runs the planner skill and pushes the day's schedule; an evening job runs the vocabulary review and records completion.
- The review queue persists to a state file so due items are computed automatically at day 1 / 3 / 7 / 15 / 30.

### Phase 3 — Grok Voice speaking practice

- The speaking coach skill is connected to Grok Voice for real-time spoken dialogue.
- The bot tracks recurring errors across sessions, updates the review queue automatically, and sends a short post-practice summary.
- Completed sessions feed back into the planner's next-day schedule.

### Phase 4 — Adaptive multi-language tracks

- Parallel tracks for several languages, each with its own level, time budget, and queue.
- Difficulty adapts from review accuracy and speaking performance; weight shifts from input-heavy beginner blocks to production-heavy intermediate blocks.
- Optional integrations: calendar events, flashcard decks, listening libraries, and a progress dashboard.

## Design Principles

- **Modular skills** — Each prompt solves one job and can be tested or replaced independently.
- **Deterministic output** — Fixed Markdown schemas make plans and reports easy to diff, archive, and validate.
- **Language-agnostic** — No assumed curriculum, age group, or material; level and goal drive the content.
- **Privacy-first** — No secrets or personal data are committed; keys come from environment variables and learner state stays local.

## License

MIT. Contributions, issue reports, and prompt improvements are welcome.
