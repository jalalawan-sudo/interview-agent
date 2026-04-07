# Interview Agent

**Your AI-powered interview coach that knows you -- powered by Claude**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Powered by Claude](https://img.shields.io/badge/powered%20by-Claude-orange.svg)](https://www.anthropic.com)

---

Most interview prep tools give you the same generic advice regardless of who you are.
Interview Agent is different: it reads your actual resume, understands your background,
and tailors every question, piece of feedback, and negotiation script to *you*.
Drop in your resume, set your API key, and start practicing in under two minutes.

---

## Features

| Skill | What it does |
|-------|-------------|
| **Mock Interview** | Realistic 5-question interview with per-answer feedback and a final scored assessment |
| **Question Generator** | Behavioral, technical, situational, and "questions to ask" tailored to your background |
| **Answer Coach** | STAR-method breakdown of your answers with a polished improved version |
| **Company Research** | Interview prep brief: culture signals, likely format, smart questions to ask |
| **Salary Prep** | Market rate context, word-for-word negotiation scripts, red flags to watch |
| **Session History** | All sessions auto-saved as JSON for review and tracking progress |

All responses stream character by character directly to your terminal.
Every session is saved locally -- nothing is stored on any server.

---

## Quick Start

```bash
# 1. Clone and set up
git clone https://github.com/jalalawan-sudo/interview-agent.git
cd interview-agent
bash setup.sh

# 2. Add your API key (free at https://console.anthropic.com)
#    Edit .env and set ANTHROPIC_API_KEY=sk-ant-...

# 3. Drop your resume and run
cp /path/to/your/resume.pdf profile/
source venv/bin/activate
python interview_agent.py
```

That's it. The agent reads your resume automatically and personalizes every session.

---

## How Resume Drop Works

Place your resume in the `profile/` directory. Any name, any supported format:

```
interview-agent/
└── profile/
    ├── README.md          <- instructions
    ├── sample_profile.md  <- example (not loaded as a real profile)
    └── your_resume.pdf    <- YOUR FILE GOES HERE
```

Supported formats: **PDF** (best), **DOCX**, **Markdown (.md)**, **plain text (.txt)**

The agent finds your file automatically. Your resume is sent to the Claude API only
when you run a session -- it is never stored on Anthropic's servers beyond the API call,
and the `.gitignore` is pre-configured to keep it out of version control.

---

## Example Session

```
  Interview Agent  v0.1.0
  Welcome, Alex Rivera
  Resume loaded: resume.pdf
  Powered by Claude

  1   Mock Interview              Realistic 5-question interview with honest feedback
  2   Generate Interview Questions Tailored behavioral, technical & situational questions
  3   Research a Company          Interview prep brief: culture, format, smart questions
  4   Coach My Answer             STAR-method analysis + polished improved answer
  5   Salary Negotiation Prep     Market rates, scripts, and red flags to watch
  6   View Session History        Browse your saved practice sessions
  7   Exit

Choose an option (1-7): 1

Target role: Staff Software Engineer
Company name: Stripe
Interview type [behavioral/technical/mixed]: mixed

  Starting your mixed interview at Stripe for Staff Software Engineer.
  Type your answers after each question. Press Enter to submit.

Interviewer: Tell me about a time you led a significant architectural
change that had cross-team impact. Walk me through your decision-making
process and what happened.

You (Q1): At DataScale, I led the migration of 15 microservices from
EC2 to Kubernetes...

Interviewer: Good answer. You clearly articulated the business driver
and the outcome. One thing missing: how you brought skeptical
stakeholders along -- that matters at Staff level. Next question...
```

---

## Claude Code Integration

Interview Agent ships with slash commands for Claude Code users.
No menu needed -- run skills directly from within your editor.

```
/mock-interview              Full mock interview session
/prep-questions [role] at [company]  Generate a question set
/research-company [company] for [role]  Company prep brief
/review-answer               STAR coaching on any answer
/salary-prep                 Compensation negotiation guide
```

Slash command files live in `.claude/commands/` and work out of the box
with [Claude Code](https://claude.ai/code).

---

## Skills Reference

### Mock Interview (`/mock-interview`)

Conducts a 5-question interview as a senior interviewer at your target company.
Gives honest per-answer feedback and a final scored assessment:

- Communication (1-5)
- Technical Depth (1-5)
- Cultural Fit (1-5)
- Overall Readiness (1-5)

### Question Generator (`/prep-questions`)

Generates questions specifically tied to your resume, not generic lists:

- 5 behavioral questions
- 5 technical/functional questions
- 3 situational questions
- 3 questions to ask the interviewer

### Answer Coach (`/review-answer`)

Paste any question and your answer. Get back:

- STAR breakdown (what you covered in each component)
- Strengths (specific, not generic praise)
- Gaps (honest assessment of what was missing)
- Improved version (polished rewrite ready to practice)

### Company Research (`/research-company`)

Generates a targeted prep brief covering:

- Business model and recent trajectory
- Culture signals (what they actually reward)
- Likely interview format for your role type
- 3 smart, specific questions to ask the interviewer
- Industry context and talking points

### Salary Prep (`/salary-prep`)

Provides market rate context and word-for-word scripts:

- Counter-offer script
- Competing offer leverage script
- Response to "What are you currently making?" (including states where it's illegal to ask)
- Red flags to watch: lowball signals, equity tricks, exploding offers

---

## Project Structure

```
interview-agent/
├── interview_agent.py    Main CLI entry point
├── agent/
│   ├── core.py           InterviewAgent class -- Claude API + streaming
│   ├── profile.py        ProfileLoader -- PDF/DOCX/MD/TXT parsing
│   ├── session.py        SessionManager -- JSON session logs
│   └── skills/
│       ├── mock_interview.py
│       ├── question_gen.py
│       ├── answer_coach.py
│       ├── company_research.py
│       └── salary_prep.py
├── profile/              Drop your resume here
├── sessions/             Auto-saved session logs
├── .claude/commands/     Slash commands for Claude Code
├── setup.sh              One-command setup
└── .env.example          API key template
```

---

## Adding a New Skill

1. Create `agent/skills/my_skill.py` with a class that has `run(agent, profile, context) -> dict`
2. Add it to `agent/skills/__init__.py`
3. Add a menu entry in `MENU_ITEMS` in `interview_agent.py`
4. Add a `skill_map` entry in `run_skill()` in `interview_agent.py`
5. Add a system prompt case in `agent/core.py` `build_system_prompt()`
6. Optionally add `.claude/commands/my-skill.md`

See `CLAUDE.md` for the full developer guide.

---

## Requirements

- Python 3.10+
- Anthropic API key (free tier available at [console.anthropic.com](https://console.anthropic.com))
- Dependencies: `anthropic`, `rich`, `pdfplumber`, `python-docx`, `python-dotenv`

---

## Contributing

Contributions are welcome. Please open an issue before submitting a large PR.

Ideas for new skills:
- Offer letter review and red-flag analysis
- Technical take-home project debrief
- LinkedIn profile optimizer
- Recruiter email / follow-up drafting
- Phone screen simulator

---

## License

MIT License. See [LICENSE](LICENSE) for details.

---

*Built with [Claude](https://www.anthropic.com) by Anthropic.*
