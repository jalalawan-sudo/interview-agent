"""Salary negotiation prep skill -- market analysis and scripted negotiation strategies."""

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

console = Console()


class SalaryPrepSkill:
    """
    Prepares candidates for compensation negotiation with market context,
    specific scripts, and red-flag awareness.
    """

    def run(self, agent, profile: dict, context: dict) -> dict:
        """
        Generate a comprehensive salary negotiation guide.

        Args:
            agent: InterviewAgent instance.
            profile: Loaded candidate profile dict.
            context: Optional pre-filled context (may be empty).

        Returns:
            Dict with session messages and context for saving.
        """
        console.print()
        console.print(Panel("[bold cyan]Salary Negotiation Prep[/bold cyan]", expand=False))
        console.print()

        console.print("[dim]All fields help calibrate the advice. Press Enter to skip optional ones.[/dim]\n")

        role = Prompt.ask("[bold]Role / title[/bold]")
        location = Prompt.ask("[bold]Location[/bold] (e.g. San Francisco CA, Remote US)")
        experience = Prompt.ask("[bold]Years of relevant experience[/bold]")
        current_comp = Prompt.ask(
            "[bold]Current total comp[/bold] (optional, e.g. $145k base + $20k bonus)",
            default="not disclosed",
        )
        target_comp = Prompt.ask(
            "[bold]Target total comp[/bold] (optional, e.g. $200k+)",
            default="not disclosed",
        )

        ctx = {
            "role": role,
            "location": location,
            "experience": experience,
            "current_comp": current_comp,
            "target_comp": target_comp,
        }
        system = agent.build_system_prompt("salary_prep", ctx)

        user_message = (
            f"Help me prepare for salary negotiation for the {role} role in {location}. "
            f"I have {experience} years of experience. "
            f"Current comp: {current_comp}. Target: {target_comp}. "
            "Provide all four sections from your instructions with specific, usable language."
        )

        messages = [{"role": "user", "content": user_message}]

        console.print()
        console.print(Panel(
            f"Preparing negotiation guide for [bold cyan]{role}[/bold cyan] in [bold]{location}[/bold]...",
            border_style="blue",
            expand=False,
        ))
        console.print()

        response = agent.chat(messages, system)
        messages.append({"role": "assistant", "content": response})

        # Allow scenario-specific follow-ups
        while True:
            console.print()
            follow_up = Prompt.ask(
                "[dim]Want scripts for a specific scenario? (or press Enter to finish)[/dim]",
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
            "[bold green]Negotiation guide complete.[/bold green] "
            "Practice the scripts out loud before your offer call.",
            expand=False,
        ))

        return {"messages": messages, "context": ctx}
