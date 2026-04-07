"""Company research skill -- generates a targeted interview prep brief."""

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

console = Console()


class CompanyResearcher:
    """
    Produces a concise, actionable interview prep brief for a target company.

    Covers business context, culture signals, likely interview format,
    smart questions to ask, and industry topics worth mentioning.
    """

    def run(self, agent, profile: dict, context: dict) -> dict:
        """
        Generate a company research brief tailored to the candidate's role.

        Args:
            agent: InterviewAgent instance.
            profile: Loaded candidate profile dict.
            context: Optional pre-filled context (may be empty).

        Returns:
            Dict with session messages and context for saving.
        """
        console.print()
        console.print(Panel("[bold cyan]Company Research Brief[/bold cyan]", expand=False))
        console.print()

        company = Prompt.ask("[bold]Company name[/bold] (e.g. Stripe, NASA JPL)")
        role = Prompt.ask("[bold]Role you are applying for[/bold]")

        ctx = {"company": company, "role": role}
        system = agent.build_system_prompt("company_research", ctx)

        user_message = (
            f"Generate a complete interview prep brief for {company}, "
            f"where I am interviewing for the {role} role. "
            "Cover all five sections specified in your instructions. Be specific and practical."
        )

        messages = [{"role": "user", "content": user_message}]

        console.print()
        console.print(Panel(
            f"Researching [bold cyan]{company}[/bold cyan] for the [bold]{role}[/bold] role...",
            border_style="blue",
            expand=False,
        ))
        console.print()

        response = agent.chat(messages, system)
        messages.append({"role": "assistant", "content": response})

        # Allow follow-up research questions
        while True:
            console.print()
            follow_up = Prompt.ask(
                "[dim]Want to dig deeper on anything? (or press Enter to finish)[/dim]",
                default="",
            )
            if not follow_up.strip():
                break

            messages.append({"role": "user", "content": follow_up})
            console.print()
            response = agent.chat(messages, system)
            messages.append({"role": "assistant", "content": response})

        console.print()
        console.print(Panel(
            "[bold green]Research brief complete.[/bold green] "
            "Review the smart questions section before your interview.",
            expand=False,
        ))

        return {"messages": messages, "context": ctx}
