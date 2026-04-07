"""Answer coaching skill -- STAR-method analysis and feedback on interview answers."""

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

console = Console()


class AnswerCoach:
    """
    Coaches candidates on individual interview answers using the STAR method.

    Provides a structured breakdown: what worked, what was missing,
    and a polished improved version of their answer.
    """

    def run(self, agent, profile: dict, context: dict) -> dict:
        """
        Analyze a single interview answer with STAR-method coaching.

        Args:
            agent: InterviewAgent instance.
            profile: Loaded candidate profile dict.
            context: Optional pre-filled context (may be empty).

        Returns:
            Dict with session messages and context for saving.
        """
        console.print()
        console.print(Panel("[bold cyan]Answer Coach -- STAR Method[/bold cyan]", expand=False))
        console.print()

        console.print(
            "[dim]Paste the interview question you were asked, then press Enter twice.[/dim]\n"
        )
        question = self._multiline_input("Interview question")

        console.print()
        console.print(
            "[dim]Now paste your answer (or how you'd answer it), then press Enter twice.[/dim]\n"
        )
        answer = self._multiline_input("Your answer")

        ctx = {"question": question, "answer": answer}
        system = agent.build_system_prompt("answer_coach", ctx)

        user_message = (
            f"Please analyze my interview answer using the STAR method.\n\n"
            f"**Interview Question:**\n{question}\n\n"
            f"**My Answer:**\n{answer}\n\n"
            "Provide your full structured feedback as instructed."
        )

        messages = [{"role": "user", "content": user_message}]

        console.print()
        console.print(Panel("Analyzing your answer...", border_style="blue", expand=False))
        console.print()

        response = agent.chat(messages, system)
        messages.append({"role": "assistant", "content": response})

        # Allow follow-up coaching questions
        while True:
            console.print()
            follow_up = Prompt.ask(
                "[dim]Follow-up question? (or press Enter to finish)[/dim]",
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
            "[bold green]Coaching complete.[/bold green] Practice the improved version until it flows naturally.",
            expand=False,
        ))

        return {"messages": messages, "context": ctx}

    def _multiline_input(self, prompt_label: str) -> str:
        """
        Collect multi-line input from the user, terminated by a blank line.

        Args:
            prompt_label: Label shown before the input block.

        Returns:
            Concatenated multi-line string.
        """
        console.print(f"[bold]{prompt_label}:[/bold] (blank line to finish)")
        lines: list[str] = []
        while True:
            try:
                line = input()
            except EOFError:
                break
            if line == "" and lines and lines[-1] == "":
                # Two consecutive blank lines signals end of input
                break
            lines.append(line)
        return "\n".join(lines).strip()
