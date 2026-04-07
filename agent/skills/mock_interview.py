"""Mock interview skill -- conducts a realistic 5-question interview session."""

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.text import Text

console = Console()

INTERVIEW_TYPES = ["behavioral", "technical", "mixed"]


class MockInterviewSkill:
    """
    Runs an interactive mock interview via Claude.

    The agent acts as a senior interviewer at the target company,
    asks one question at a time, gives honest per-answer feedback,
    and delivers a final scored assessment.
    """

    def run(self, agent, profile: dict, context: dict) -> dict:
        """
        Execute a full mock interview session.

        Args:
            agent: InterviewAgent instance.
            profile: Loaded candidate profile dict.
            context: Optional pre-filled context (may be empty).

        Returns:
            Dict with session messages and context for saving.
        """
        console.print()
        console.print(Panel("[bold cyan]Mock Interview[/bold cyan]", expand=False))
        console.print()

        # Gather context from user
        role = Prompt.ask("[bold]Target role[/bold] (e.g. Senior Data Scientist)")
        company = Prompt.ask("[bold]Company name[/bold] (e.g. Google, or press Enter to skip)", default="a top company")
        interview_type = Prompt.ask(
            "[bold]Interview type[/bold]",
            choices=INTERVIEW_TYPES,
            default="mixed",
        )

        ctx = {"role": role, "company": company, "interview_type": interview_type}
        system = agent.build_system_prompt("mock_interview", ctx)

        messages: list[dict] = []

        console.print()
        console.print(
            Panel(
                f"Starting your [bold]{interview_type}[/bold] interview at "
                f"[bold cyan]{company}[/bold cyan] for [bold]{role}[/bold].\n"
                "Type your answers after each question. Press Enter to submit.\n"
                "Type [bold red]exit[/bold red] at any time to end the session.",
                title="Interview Starting",
                border_style="green",
            )
        )
        console.print()

        # Kick off -- ask Claude to start with the first question
        opening = [{"role": "user", "content": "Please begin the interview. Ask your first question."}]
        messages.extend(opening)

        console.print("[bold cyan]Interviewer:[/bold cyan] ", end="")
        response = agent.chat(opening, system)
        messages.append({"role": "assistant", "content": response})

        question_count = 1

        while question_count <= 5:
            console.print()
            user_answer = Prompt.ask(
                f"[bold green]You (Q{question_count})[/bold green]"
            )

            if user_answer.strip().lower() == "exit":
                console.print("\n[yellow]Interview ended early.[/yellow]")
                break

            messages.append({"role": "user", "content": user_answer})
            console.print()
            console.print("[bold cyan]Interviewer:[/bold cyan] ", end="")
            response = agent.chat(messages, system)
            messages.append({"role": "assistant", "content": response})

            question_count += 1

            # Detect if the interview has concluded (Claude included final assessment)
            lower_resp = response.lower()
            if any(
                phrase in lower_resp
                for phrase in ["overall readiness", "final assessment", "interview is complete"]
            ):
                break

        console.print()
        console.print(Panel("[bold green]Interview session complete.[/bold green]", expand=False))

        return {"messages": messages, "context": ctx}
