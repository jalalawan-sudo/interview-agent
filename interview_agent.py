"""
Interview Agent -- AI-powered interview preparation assistant.

Entry point for the CLI. Loads resume, renders the main menu,
dispatches to skill modules, and auto-saves sessions.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

# Load .env before importing agent modules so API key is available
load_dotenv()

from agent.core import InterviewAgent
from agent.profile import ProfileLoader
from agent.session import SessionManager
from agent.skills import (
    AnswerCoach,
    CompanyResearcher,
    MockInterviewSkill,
    QuestionGenerator,
    SalaryPrepSkill,
)

console = Console()

VERSION = "0.1.0"

MENU_ITEMS = [
    ("1", "Mock Interview",               "Realistic 5-question interview with honest feedback"),
    ("2", "Generate Interview Questions",  "Tailored behavioral, technical & situational questions"),
    ("3", "Research a Company",            "Interview prep brief: culture, format, smart questions"),
    ("4", "Coach My Answer",               "STAR-method analysis + polished improved answer"),
    ("5", "Salary Negotiation Prep",       "Market rates, scripts, and red flags to watch"),
    ("6", "View Session History",          "Browse your saved practice sessions"),
    ("7", "Exit",                          ""),
]


def print_banner(profile: dict | None) -> None:
    """Render the welcome banner with candidate name and version."""
    name_line = f"Welcome, [bold cyan]{profile['name']}[/bold cyan]" if profile else "Welcome"
    file_line = (
        f"[dim]Resume loaded: {Path(profile['file_path']).name}[/dim]"
        if profile
        else "[yellow]No resume found -- drop your resume in profile/ for personalized coaching.[/yellow]"
    )
    console.print()
    console.print(
        Panel(
            f"[bold white]Interview Agent[/bold white]  [dim]v{VERSION}[/dim]\n"
            f"{name_line}\n"
            f"{file_line}",
            subtitle="[dim]Powered by Claude[/dim]",
            border_style="cyan",
            padding=(1, 4),
        )
    )
    console.print()


def print_menu() -> None:
    """Render the main menu as a rich table."""
    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
    table.add_column("", style="bold cyan", width=3)
    table.add_column("", style="bold white", width=32)
    table.add_column("", style="dim")

    for key, label, desc in MENU_ITEMS:
        icon_map = {
            "1": "🎤", "2": "❓", "3": "🔍",
            "4": "📝", "5": "💰", "6": "📂", "7": "🚪",
        }
        icon = icon_map.get(key, "  ")
        table.add_row(key, f"{icon}  {label}", desc)

    console.print(table)


def view_session_history(session_manager: SessionManager) -> None:
    """Display recent sessions in a formatted table."""
    sessions = session_manager.load_recent(limit=10)
    console.print()

    if not sessions:
        console.print(Panel(
            "[dim]No sessions found yet. Complete a skill to save your first session.[/dim]",
            title="Session History",
            expand=False,
        ))
        return

    table = Table(title="Recent Sessions", box=box.ROUNDED, show_lines=False)
    table.add_column("Timestamp", style="cyan", width=22)
    table.add_column("Mode", style="bold white", width=20)
    table.add_column("Candidate", width=18)
    table.add_column("Context", style="dim")
    table.add_column("Messages", justify="right", width=9)

    mode_labels = {
        "mock_interview": "Mock Interview",
        "question_gen": "Question Gen",
        "answer_coach": "Answer Coach",
        "company_research": "Company Research",
        "salary_prep": "Salary Prep",
    }

    for s in sessions:
        ctx = s.get("context", {})
        ctx_summary = ", ".join(f"{k}={v}" for k, v in ctx.items() if v and k != "answer") or "--"
        table.add_row(
            s.get("timestamp", "")[:19],
            mode_labels.get(s.get("mode", ""), s.get("mode", "")),
            s.get("profile_name", "--"),
            ctx_summary[:50],
            str(s.get("message_count", 0)),
        )

    console.print(table)


def run_skill(
    choice: str,
    agent: InterviewAgent,
    profile: dict | None,
    session_manager: SessionManager,
) -> None:
    """
    Dispatch the user's menu choice to the appropriate skill.

    Args:
        choice: Menu option string ('1'-'6').
        agent: Initialized InterviewAgent.
        profile: Candidate profile dict, or None.
        session_manager: SessionManager instance.
    """
    skill_map: dict[str, tuple] = {
        "1": (MockInterviewSkill(), "mock_interview"),
        "2": (QuestionGenerator(), "question_gen"),
        "3": (CompanyResearcher(), "company_research"),
        "4": (AnswerCoach(), "answer_coach"),
        "5": (SalaryPrepSkill(), "salary_prep"),
    }

    if choice not in skill_map:
        return

    skill_instance, mode = skill_map[choice]
    safe_profile = profile or {}

    try:
        result = skill_instance.run(agent, safe_profile, {})
        # Auto-save the session
        saved_path = session_manager.save(
            mode=mode,
            profile_name=safe_profile.get("name", "unknown"),
            messages=result.get("messages", []),
            context=result.get("context", {}),
        )
        console.print(f"\n[dim]Session saved: {saved_path.name}[/dim]")
    except KeyboardInterrupt:
        console.print("\n\n[yellow]Skill interrupted.[/yellow]")
    except Exception as exc:
        console.print(f"\n[bold red]Error during skill:[/bold red] {exc}")


def main() -> None:
    """Main entry point -- render menu and dispatch user choices."""
    # Handle --help / --version flags
    if len(sys.argv) > 1:
        flag = sys.argv[1].lower()
        if flag in ("--help", "-h"):
            console.print(
                Panel(
                    "[bold]Usage:[/bold] python interview_agent.py\n\n"
                    "Drop your resume (PDF, DOCX, or .md) into [cyan]profile/[/cyan],\n"
                    "set [cyan]ANTHROPIC_API_KEY[/cyan] in [cyan].env[/cyan], then run.\n\n"
                    "[bold]Slash commands (Claude Code users):[/bold]\n"
                    "  /mock-interview\n"
                    "  /prep-questions\n"
                    "  /research-company\n"
                    "  /review-answer\n"
                    "  /salary-prep",
                    title="Interview Agent Help",
                    border_style="cyan",
                )
            )
            sys.exit(0)
        elif flag in ("--version", "-v"):
            console.print(f"Interview Agent v{VERSION}")
            sys.exit(0)

    # Load environment and validate API key
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        console.print(
            Panel(
                "[bold red]ANTHROPIC_API_KEY is not set.[/bold red]\n\n"
                "1. Copy [cyan].env.example[/cyan] to [cyan].env[/cyan]\n"
                "2. Add your API key (get one free at https://console.anthropic.com)\n"
                "3. Re-run [cyan]python interview_agent.py[/cyan]",
                title="Setup Required",
                border_style="red",
            )
        )
        sys.exit(1)

    # Load resume
    loader = ProfileLoader()
    profile = loader.load()

    # Initialize core components
    agent = InterviewAgent(profile=profile or {}, api_key=api_key)
    session_manager = SessionManager()

    # Welcome banner
    print_banner(profile)

    if not profile:
        console.print(
            Panel(
                "Drop your resume into the [cyan]profile/[/cyan] directory.\n"
                "Supported formats: [bold]PDF, DOCX, Markdown (.md), plain text (.txt)[/bold]\n\n"
                "See [cyan]profile/README.md[/cyan] for instructions.\n"
                "You can still use all features without a resume, but coaching will be generic.",
                title="No Resume Found",
                border_style="yellow",
                expand=False,
            )
        )
        console.print()

    # Main loop
    while True:
        print_menu()
        try:
            choice = console.input("[bold cyan]Choose an option (1-7):[/bold cyan] ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n\n[dim]Goodbye.[/dim]")
            break

        if choice == "7":
            console.print("\n[dim]Good luck with your interviews. You've got this.[/dim]\n")
            break
        elif choice == "6":
            view_session_history(session_manager)
        elif choice in ("1", "2", "3", "4", "5"):
            run_skill(choice, agent, profile, session_manager)
        else:
            console.print("[yellow]Please enter a number from 1 to 7.[/yellow]")

        console.print()


if __name__ == "__main__":
    main()
