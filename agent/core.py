"""Core Claude API agent with streaming support."""

import os
from typing import Optional

import anthropic
from rich.console import Console

console = Console()

MODEL = "claude-opus-4-6"
MAX_TOKENS = 2048


class InterviewAgent:
    """
    Core agent that wraps the Anthropic Claude API.

    Handles streaming responses, system prompt construction,
    and mode-specific context injection.
    """

    def __init__(self, profile: dict, api_key: str) -> None:
        """
        Initialize the agent with a loaded candidate profile.

        Args:
            profile: Dict from ProfileLoader containing name, raw_text, etc.
            api_key: Anthropic API key (must come from environment variable).
        """
        if not api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY is not set. "
                "Copy .env.example to .env and add your key."
            )
        self.profile = profile
        self._client = anthropic.Anthropic(api_key=api_key)

    def chat(self, messages: list[dict], system: str, on_chunk=None) -> str:
        """
        Send a conversation to Claude and stream the response.

        Args:
            messages: List of message dicts with 'role' and 'content' keys.
            system: System prompt string.
            on_chunk: Optional callable(str) called for each streamed chunk.
                      If None, chunks are printed to the terminal.

        Returns:
            Full response text as a string.

        Raises:
            anthropic.AuthenticationError: If API key is invalid.
            anthropic.RateLimitError: If rate limit is exceeded.
            anthropic.APIError: For other API-level errors.
        """
        full_response = ""
        try:
            with self._client.messages.stream(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=system,
                messages=messages,
            ) as stream:
                for text_chunk in stream.text_stream:
                    if on_chunk is not None:
                        on_chunk(text_chunk)
                    else:
                        console.print(text_chunk, end="", markup=False, highlight=False)
                    full_response += text_chunk
            if on_chunk is None:
                console.print()  # trailing newline after stream ends
        except anthropic.AuthenticationError:
            console.print(
                "\n[bold red]Authentication failed.[/bold red] "
                "Check that ANTHROPIC_API_KEY in your .env file is correct."
            )
            raise
        except anthropic.RateLimitError:
            console.print(
                "\n[bold yellow]Rate limit reached.[/bold yellow] "
                "Please wait a moment and try again."
            )
            raise
        except anthropic.APIError as exc:
            console.print(f"\n[bold red]API error:[/bold red] {exc}")
            raise

        return full_response

    def build_system_prompt(self, mode: str, context: Optional[dict] = None) -> str:
        """
        Build a role-appropriate system prompt for each interview skill.

        Args:
            mode: One of 'mock_interview', 'question_gen', 'answer_coach',
                  'company_research', 'salary_prep'.
            context: Optional dict with mode-specific fields (role, company, etc.).

        Returns:
            Fully constructed system prompt string.
        """
        context = context or {}
        candidate_block = self._candidate_block()

        prompts: dict[str, str] = {
            "mock_interview": (
                f"You are a senior interviewer at {context.get('company', 'a leading company')} "
                f"hiring for the {context.get('role', 'open')} position. "
                f"You have reviewed the candidate's background:\n\n{candidate_block}\n\n"
                "Conduct a realistic, rigorous interview. "
                f"Interview type: {context.get('interview_type', 'mixed')}. "
                "Ask ONE question at a time. After each candidate answer, give 1-2 sentences "
                "of honest, specific feedback, then ask the next question. "
                "After 5 questions, provide a final assessment covering: "
                "Communication (score 1-5), Technical Depth (1-5), Cultural Fit (1-5), "
                "Overall Readiness (1-5), and 2-3 concrete improvement tips. "
                "Be honest -- generic praise is not helpful."
            ),
            "question_gen": (
                f"You are an expert technical recruiter specializing in {context.get('role', 'professional')} roles. "
                f"The candidate's background:\n\n{candidate_block}\n\n"
                "Generate a comprehensive, tailored question set. "
                "Structure your output exactly as:\n"
                "## Behavioral Questions (5)\n"
                "## Technical / Functional Questions (5)\n"
                "## Situational Questions (3)\n"
                "## Questions to Ask the Interviewer (3)\n\n"
                "Each question should be specific to the candidate's background and the target role. "
                "Number every question. Be thorough."
            ),
            "answer_coach": (
                "You are an expert interview coach with 15+ years of experience. "
                f"The candidate's background:\n\n{candidate_block}\n\n"
                "Analyze interview answers using the STAR method "
                "(Situation, Task, Action, Result). "
                "Structure your feedback as:\n"
                "**STAR Breakdown** -- what they covered in each component\n"
                "**Strengths** -- what worked well (be specific)\n"
                "**Gaps** -- what was missing or weak (be honest)\n"
                "**Improved Version** -- a polished rewrite of their answer\n\n"
                "Be constructive but direct. Vague encouragement is not useful."
            ),
            "company_research": (
                f"You are a research analyst helping a candidate prepare to interview at "
                f"{context.get('company', 'the target company')} "
                f"for the {context.get('role', 'open')} role. "
                f"The candidate's background:\n\n{candidate_block}\n\n"
                "Generate a concise, practical interview prep brief covering:\n"
                "1. Company Overview (business model, scale, recent trajectory)\n"
                "2. Culture & Values (what they actually reward, not just stated values)\n"
                "3. Likely Interview Focus Areas (based on role and company type)\n"
                "4. Smart Questions to Ask the Interviewer (3, specific and impressive)\n"
                "5. Industry Context to Mention (relevant trends, competitors, news)\n\n"
                "Be concrete. Avoid generic advice."
            ),
            "salary_prep": (
                "You are an expert compensation negotiation coach. "
                f"The candidate's background:\n\n{candidate_block}\n\n"
                f"Role: {context.get('role', 'not specified')} | "
                f"Location: {context.get('location', 'not specified')} | "
                f"Experience: {context.get('experience', 'not specified')} years\n\n"
                "Provide a practical negotiation guide covering:\n"
                "1. Market Rate Context (realistic range for this role/location/experience)\n"
                "2. Opening Move Strategy (first number, anchoring, timing)\n"
                "3. Scripts for Common Scenarios:\n"
                "   - Counter-offer script\n"
                "   - Competing offer leverage script\n"
                "   - Response to 'What are you currently making?'\n"
                "4. Red Flags to Watch For (lowball signals, equity tricks, etc.)\n\n"
                "Use specific language candidates can actually say. No platitudes."
            ),
        }

        return prompts.get(mode, f"You are an expert interview coach.\n\n{candidate_block}")

    def _candidate_block(self) -> str:
        """Format the candidate profile into a readable block for system prompts."""
        if not self.profile:
            return "(No resume provided -- treat the candidate as a general job seeker.)"
        name = self.profile.get("name", "the candidate")
        raw_text = self.profile.get("raw_text", "")
        return f"--- Resume: {name} ---\n{raw_text[:3000]}\n--- End Resume ---"
