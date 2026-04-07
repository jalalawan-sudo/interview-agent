"""Question generation skill -- produces a tailored interview question set."""

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

console = Console()

INTERVIEW_TYPES = ["behavioral", "technical", "mixed"]


class QuestionGenerator:
    """
    Generates a structured, role-specific set of interview questions.

    Output includes behavioral, technical/functional, situational,
    and questions for the candidate to ask the interviewer.
    """

    def run(self, agent, profile: dict, context: dict) -> dict:
        """
        Generate interview questions tailored to the candidate and role.

        Args:
            agent: InterviewAgent instance.
            profile: Loaded candidate profile dict.
            context: Optional pre-filled context (may be empty).

        Returns:
            Dict with session messages and context for saving.
        """
        console.print()
        console.print(Panel("[bold cyan]Generate Interview Questions[/bold cyan]", expand=False))
        console.print()

        role = Prompt.ask("[bold]Target role[/bold] (e.g. Product Manager)")
        company = Prompt.ask(
            "[bold]Company name[/bold] (press Enter to skip)",
            default="",
        )
        interview_type = Prompt.ask(
            "[bold]Interview type[/bold]",
            choices=INTERVIEW_TYPES,
            default="mixed",
        )

        ctx = {"role": role, "company": company, "interview_type": interview_type}
        system = agent.build_system_prompt("question_gen", ctx)

        company_part = f" at {company}" if company else ""
        user_message = (
            f"Generate a comprehensive {interview_type} interview question set "
            f"for the {role} role{company_part}. "
            "Tailor the questions specifically to the candidate's background shown in my resume. "
            "Format exactly as specified in your instructions."
        )

        messages = [{"role": "user", "content": user_message}]

        console.print()
        console.print(Panel(
            f"Generating [bold]{interview_type}[/bold] questions for "
            f"[bold cyan]{role}[/bold cyan]{company_part}...",
            border_style="blue",
            expand=False,
        ))
        console.print()

        response = agent.chat(messages, system)
        messages.append({"role": "assistant", "content": response})

        console.print()
        console.print(Panel(
            "[bold green]Done![/bold green] Save these questions in a doc and practice answering each one out loud.",
            expand=False,
        ))

        return {"messages": messages, "context": ctx}
