# CLAUDE.md -- Interview Agent

This file provides guidance to Claude Code when working in this repository.

## Project Purpose

Interview Agent is an AI-powered interview preparation CLI. It reads the user's
resume from `profile/`, then provides five coaching modes powered by Claude:
mock interviews, question generation, answer coaching (STAR method),
company research briefs, and salary negotiation prep.

## How to Run

```bash
python interview_agent.py          # main menu
python interview_agent.py --help   # usage info
python interview_agent.py --version
```

Prerequisites: `.env` with `ANTHROPIC_API_KEY`, dependencies installed,
and a resume file in `profile/`.

## Architecture

```
interview_agent.py     CLI entry point -- menu, dispatch, session saving
agent/
  core.py              InterviewAgent class: Claude API, streaming, system prompts
  profile.py           ProfileLoader: PDF/DOCX/MD/TXT parsing
  session.py           SessionManager: save/load JSON session logs
  skills/
    mock_interview.py  MockInterviewSkill
    question_gen.py    QuestionGenerator
    answer_coach.py    AnswerCoach
    company_research.py CompanyResearcher
    salary_prep.py     SalaryPrepSkill
profile/               Drop resume here (gitignored except sample_profile.md)
sessions/              Auto-saved session JSON files (gitignored)
.claude/commands/      Slash commands for Claude Code users
```

## How Skills Work

Each skill is a class with a single `run(agent, profile, context)` method.

1. `run()` collects any needed input from the user via `rich.prompt.Prompt`
2. Builds a `messages` list and calls `agent.chat(messages, system)` -- this streams to terminal
3. Returns `{"messages": [...], "context": {...}}` -- the caller saves the session

The system prompt is always built by `agent.build_system_prompt(mode, ctx)`,
which injects the candidate's resume text.

## Adding a New Skill

1. Create `agent/skills/my_skill.py` with a class `MySkill` and a `run()` method
2. Add to `agent/skills/__init__.py` imports and `__all__`
3. Add a menu entry to `MENU_ITEMS` in `interview_agent.py`
4. Add a `skill_map` entry in `run_skill()` in `interview_agent.py`
5. Add a system prompt case in `agent/core.py` `build_system_prompt()`
6. Optionally add a slash command in `.claude/commands/`

## Security Notes

- API key: ONLY from `os.environ.get('ANTHROPIC_API_KEY')`. Never hardcoded.
- File ops: all use `pathlib.Path` with explicit boundary checks against
  `PROFILE_DIR` and `SESSIONS_DIR`.
- Session filenames: sanitized with `re.sub(r'[^a-zA-Z0-9_-]', '_', name)`.
- No `subprocess` with user input, no `eval()`, no `exec()`.

## Model

`claude-opus-4-6` -- set as `MODEL` constant in `agent/core.py`.
To change model, update that constant.

## Testing

```bash
# Quick import check (no API call)
python interview_agent.py --help

# Full test (requires valid ANTHROPIC_API_KEY)
python interview_agent.py
```

There is no automated test suite yet. Contributions welcome.
