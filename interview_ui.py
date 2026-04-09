"""
Interview Agent — three-panel Textual TUI.

Layout:
  Left   Transcript (full conversation, scrollable)
  Center Talking Points (key bullets from last AI response, clickable)
  Right  History (recent sessions)

All three panels are resizable by dragging the dividers between them.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from textual import events, work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.reactive import reactive
from textual.widgets import Footer, Header, Input, Label, ListItem, ListView, RichLog, Static

from agent.core import InterviewAgent
from agent.profile import ProfileLoader
from agent.session import SessionManager

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SKILL_LABELS: dict[str, str] = {
    "mock_interview": "Mock Interview",
    "question_gen": "Question Generator",
    "answer_coach": "Answer Coach",
    "company_research": "Company Research",
    "salary_prep": "Salary Prep",
}

SKILL_ICONS: dict[str, str] = {
    "mock_interview": "🎤",
    "question_gen": "❓",
    "answer_coach": "📝",
    "company_research": "🔍",
    "salary_prep": "💰",
}

# Context fields (key, display_prompt, default_value) per skill
CTX_FIELDS: dict[str, list[tuple[str, str, str]]] = {
    "mock_interview": [
        ("role", "Target role  (e.g. Senior Data Scientist)", ""),
        ("company", "Company name  (press Enter to skip)", "a top company"),
        ("interview_type", "Interview type  [behavioral / technical / mixed]", "mixed"),
    ],
    "question_gen": [
        ("role", "Target role", ""),
        ("company", "Company  (optional)", ""),
    ],
    "company_research": [
        ("company", "Company name", ""),
        ("role", "Role you are interviewing for", ""),
    ],
    "answer_coach": [
        ("question", "What interview question did they ask you?", ""),
        ("answer", "Your answer  (paste or describe briefly)", ""),
    ],
    "salary_prep": [
        ("role", "Target role", ""),
        ("location", "Location  (e.g. San Francisco, CA)", ""),
        ("experience", "Years of relevant experience", ""),
    ],
}


# ---------------------------------------------------------------------------
# Talking-points extractor
# ---------------------------------------------------------------------------

def extract_talking_points(text: str, max_points: int = 5) -> list[str]:
    """
    Pull 3-5 concise talking points from an AI response.

    Prefers explicit numbered/bulleted lists, then section headers,
    then first sentences of paragraphs as a fallback.
    Returns plain strings (no markdown syntax).
    """
    lines = text.split("\n")
    points: list[str] = []

    for line in lines:
        s = line.strip()
        if not s:
            continue
        # Numbered list: "1. Something"
        m = re.match(r"^\d+\.\s+(.+)", s)
        if m:
            clean = re.sub(r"\*+", "", m.group(1)).strip()
            if clean:
                points.append(clean[:100])
                continue
        # Bullets: - / * / •
        m = re.match(r"^[-*•]\s+(.+)", s)
        if m:
            clean = re.sub(r"\*+", "", m.group(1)).strip()
            if clean:
                points.append(clean[:100])
                continue
        # Bold section headers: **Something** or ## Something
        m = re.match(r"^(?:\*\*|##\s*)([^*\n]+?)(?:\*\*)?$", s)
        if m:
            clean = m.group(1).strip()
            if clean and len(clean) < 80 and not re.match(r"^\d", clean):
                points.append(clean[:100])

    # Fallback: first sentence of each paragraph
    if not points:
        paras = [p.strip() for p in text.split("\n\n") if len(p.strip()) > 20]
        for para in paras[:max_points]:
            flat = para.replace("\n", " ")
            first = re.split(r"(?<=[.!?])\s", flat)[0]
            clean = re.sub(r"\*+", "", first).strip()
            if 10 < len(clean) < 120:
                points.append(clean[:100])

    return points[:max_points]


# ---------------------------------------------------------------------------
# Drag handle (resizable divider)
# ---------------------------------------------------------------------------

class DragHandle(Static):
    """One-column vertical bar; drag left/right to resize adjacent panels."""

    DEFAULT_CSS = """
    DragHandle {
        width: 1;
        height: 100%;
        background: $primary-darken-3;
        color: $primary-lighten-1;
        content-align: center middle;
    }
    DragHandle:hover {
        background: $accent-darken-1;
        color: $accent-lighten-2;
    }
    """

    def __init__(self, left_id: str, right_id: str, **kwargs) -> None:
        super().__init__("▎", **kwargs)
        self._left_id = left_id
        self._right_id = right_id
        self._dragging = False
        self._start_x: int = 0
        self._left_start: int = 0
        self._right_start: int = 0

    def on_mouse_down(self, event: events.MouseDown) -> None:
        left = self.app.query_one(f"#{self._left_id}")
        right = self.app.query_one(f"#{self._right_id}")
        self._dragging = True
        self._start_x = event.screen_x
        self._left_start = left.size.width
        self._right_start = right.size.width
        self.capture_mouse()
        event.stop()

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if not self._dragging:
            return
        delta = event.screen_x - self._start_x
        left = self.app.query_one(f"#{self._left_id}")
        right = self.app.query_one(f"#{self._right_id}")
        new_left = max(12, self._left_start + delta)
        new_right = max(12, self._right_start - delta)
        left.styles.width = new_left
        right.styles.width = new_right
        event.stop()

    def on_mouse_up(self, event: events.MouseUp) -> None:
        self._dragging = False
        self.release_mouse()
        event.stop()


# ---------------------------------------------------------------------------
# Main app
# ---------------------------------------------------------------------------

class InterviewApp(App):
    """Three-panel interview coaching TUI."""

    TITLE = "Interview Agent"
    CSS = """
    Screen {
        background: $surface-darken-1;
    }

    /* ── skill bar ─────────────────────────────────────────────────────── */
    #skill_bar {
        height: 1;
        background: $primary-darken-3;
        padding: 0 1;
    }
    #mode_label {
        width: auto;
        color: $accent-lighten-1;
    }
    #status_label {
        width: 1fr;
        color: $text-muted;
        text-align: right;
    }

    /* ── main three-pane area ───────────────────────────────────────────── */
    #main {
        height: 1fr;
    }

    #transcript {
        width: 40%;
        background: $surface;
        border-right: none;
    }
    #talking_points_pane {
        width: 32%;
        background: $surface-darken-1;
    }
    #history_pane {
        width: 27%;
        background: $surface-darken-2;
    }

    /* pane headers */
    .pane_header {
        height: 1;
        background: $primary-darken-2;
        color: $text;
        padding: 0 1;
        text-style: bold;
    }

    /* transcript log */
    #log {
        height: 1fr;
        padding: 0 1;
        scrollbar-gutter: stable;
    }

    /* talking points list */
    #tp_list {
        height: 1fr;
        padding: 0 0;
    }
    #tp_list > ListItem {
        padding: 0 1;
        color: $text;
    }
    #tp_list > ListItem:hover {
        background: $accent-darken-2;
    }
    #tp_list > ListItem.--highlight {
        background: $accent-darken-1;
    }
    #tp_empty {
        padding: 1 1;
        color: $text-muted;
        text-style: italic;
    }

    /* history list */
    #history_list {
        height: 1fr;
        padding: 0 0;
    }
    #history_list > ListItem {
        padding: 0 1;
        height: auto;
        color: $text;
    }
    #history_list > ListItem:hover {
        background: $primary-darken-2;
    }
    #history_list > ListItem.--highlight {
        background: $primary-darken-1;
    }

    /* input bar */
    #user_input {
        dock: bottom;
        height: 3;
        border-top: solid $primary-darken-1;
        background: $surface;
    }
    """

    BINDINGS = [
        ("ctrl+1", "skill('mock_interview')", "Mock Interview"),
        ("ctrl+2", "skill('question_gen')", "Questions"),
        ("ctrl+3", "skill('company_research')", "Company Research"),
        ("ctrl+4", "skill('answer_coach')", "Answer Coach"),
        ("ctrl+5", "skill('salary_prep')", "Salary Prep"),
        ("escape", "cancel", "Cancel"),
        ("ctrl+q", "quit", "Quit"),
    ]

    mode: reactive[str] = reactive("menu")

    # ------------------------------------------------------------------
    def __init__(self) -> None:
        super().__init__()
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        loader = ProfileLoader()
        self.profile: dict = loader.load() or {}
        self.agent = InterviewAgent(profile=self.profile, api_key=api_key)
        self.session_mgr = SessionManager()

        # Conversation state
        self.messages: list[dict] = []
        self.system_prompt: str = ""
        self.current_skill: str = ""
        self.ctx: dict = {}
        self.ctx_fields: list[tuple[str, str, str]] = []
        self.ctx_idx: int = 0
        self.question_count: int = 0

        # Talking points (plain strings in order)
        self._tp_points: list[str] = []
        # Approximate log line offsets for each AI turn
        self._tp_offsets: list[int] = []
        self._log_line_count: int = 0

    # ------------------------------------------------------------------
    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="skill_bar"):
            yield Label("Interview Agent", id="mode_label")
            yield Label("Ctrl+1-5 start skill  •  Drag dividers to resize  •  Ctrl+Q quit", id="status_label")
        with Horizontal(id="main"):
            with Vertical(id="transcript"):
                yield Label("Transcript", classes="pane_header")
                yield RichLog(id="log", highlight=False, markup=True, wrap=True)
            yield DragHandle("transcript", "talking_points_pane", id="drag1")
            with Vertical(id="talking_points_pane"):
                yield Label("Talking Points", classes="pane_header")
                yield ListView(id="tp_list")
            yield DragHandle("talking_points_pane", "history_pane", id="drag2")
            with Vertical(id="history_pane"):
                yield Label("History", classes="pane_header")
                yield ListView(id="history_list")
        yield Input(placeholder="Select a skill above (Ctrl+1-5) to begin...", id="user_input")
        yield Footer()

    def on_mount(self) -> None:
        self._show_welcome()
        self._refresh_history()

    # ------------------------------------------------------------------
    # Logging helpers (all run on main thread)
    # ------------------------------------------------------------------

    def _log_write(self, text: str) -> None:
        """Write a line to the transcript log and track line count."""
        log = self.query_one("#log", RichLog)
        log.write(text)
        self._log_line_count += text.count("\n") + 1

    def _show_welcome(self) -> None:
        name = self.profile.get("name", "Candidate")
        file_name = Path(self.profile.get("file_path", "")).name if self.profile else None
        self._log_write(f"[bold white]Welcome, {name}[/bold white]")
        if file_name:
            self._log_write(f"[dim]Resume: {file_name}[/dim]")
        self._log_write("[dim]──────────────────────────────────────────[/dim]")
        self._log_write("  [bold cyan]Ctrl+1[/bold cyan]  Mock Interview")
        self._log_write("  [bold cyan]Ctrl+2[/bold cyan]  Generate Interview Questions")
        self._log_write("  [bold cyan]Ctrl+3[/bold cyan]  Research a Company")
        self._log_write("  [bold cyan]Ctrl+4[/bold cyan]  Coach My Answer")
        self._log_write("  [bold cyan]Ctrl+5[/bold cyan]  Salary Negotiation Prep")
        self._log_write("[dim]──────────────────────────────────────────[/dim]")
        self._log_write("[dim]Drag the dividers between panes to resize.[/dim]")
        self._log_write("")

    def _set_status(self, text: str) -> None:
        self.query_one("#status_label", Label).update(text)

    def _set_mode_label(self, text: str) -> None:
        self.query_one("#mode_label", Label).update(text)

    def _enable_input(self, placeholder: str = "Type your answer and press Enter...") -> None:
        inp = self.query_one("#user_input", Input)
        inp.disabled = False
        inp.placeholder = placeholder
        inp.focus()

    def _disable_input(self) -> None:
        inp = self.query_one("#user_input", Input)
        inp.disabled = True

    # ------------------------------------------------------------------
    # Talking points panel
    # ------------------------------------------------------------------

    def _update_talking_points(self, points: list[str], log_offset: int) -> None:
        """Replace talking points list with new bullets from the latest AI turn."""
        self._tp_points = points
        self._tp_offsets.append(log_offset)

        tp = self.query_one("#tp_list", ListView)
        tp.clear()

        if not points:
            tp.append(ListItem(Label("[dim]No key points extracted.[/dim]", id="tp_empty")))
            return

        for i, bullet in enumerate(points):
            # Short prefix number + text
            tp.append(ListItem(Label(f"[dim]{i + 1}.[/dim]  {bullet}")))

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if event.list_view.id != "tp_list":
            return
        idx = event.list_view.index
        if idx is None:
            return
        log = self.query_one("#log", RichLog)
        # Scroll to the approximate position of this talking point within
        # the most recent AI turn. We split the turn into equal segments.
        total = log.virtual_size.height
        if total <= 0 or not self._tp_points:
            return
        # Offset: anchor to bottom of log then back up by fraction
        n = len(self._tp_points)
        # Divide the last ~30% of the transcript into n slices
        bottom = total
        slice_size = max(1, int(total * 0.30 / n))
        target_y = max(0, bottom - (n - idx) * slice_size)
        log.scroll_to(y=target_y, animate=True)

    # ------------------------------------------------------------------
    # History panel
    # ------------------------------------------------------------------

    def _refresh_history(self) -> None:
        sessions = self.session_mgr.load_recent(limit=15)
        hl = self.query_one("#history_list", ListView)
        hl.clear()

        if not sessions:
            hl.append(ListItem(Label("[dim]No sessions yet.[/dim]")))
            return

        for s in sessions:
            ts_raw = s.get("timestamp", "")
            ts = ts_raw[:16].replace("T", " ") if ts_raw else "—"
            mode = s.get("mode", "")
            icon = SKILL_ICONS.get(mode, "📄")
            label_str = SKILL_LABELS.get(mode, mode.replace("_", " ").title())
            ctx = s.get("context", {})
            msgs = s.get("message_count", 0)
            candidate = s.get("profile_name", "")

            # Build a slightly expanded description
            parts: list[str] = []
            role = ctx.get("role", "")
            company = ctx.get("company", "")
            itype = ctx.get("interview_type", "")
            location = ctx.get("location", "")

            if role:
                parts.append(role)
            if company and company not in ("a top company", ""):
                parts.append(f"@ {company}")
            if itype and itype != "mixed":
                parts.append(itype)
            if location:
                parts.append(location)
            if msgs:
                parts.append(f"{msgs} msg{'s' if msgs != 1 else ''}")

            desc = "  •  ".join(parts) if parts else "no context"
            name_str = f"  [{candidate}]" if candidate and candidate != "unknown" else ""

            text = (
                f"{icon} [bold]{label_str}[/bold]{name_str}\n"
                f"[dim]{ts}[/dim]\n"
                f"[dim]{desc}[/dim]"
            )
            hl.append(ListItem(Label(text)))

    # ------------------------------------------------------------------
    # Skill dispatch
    # ------------------------------------------------------------------

    def action_skill(self, skill_mode: str) -> None:
        if self.mode == "ai_responding":
            self._set_status("Please wait — Claude is responding...")
            return
        self._start_skill(skill_mode)

    def _start_skill(self, skill_mode: str) -> None:
        self.current_skill = skill_mode
        self.messages = []
        self.ctx = {}
        self.question_count = 0
        self.mode = "gathering"

        label = SKILL_LABELS.get(skill_mode, skill_mode)
        icon = SKILL_ICONS.get(skill_mode, "")
        self._set_mode_label(f"{icon} {label}")

        self._log_write("")
        self._log_write(f"[bold yellow]━━━ {icon} {label} ━━━[/bold yellow]")
        self._log_write("")

        self.ctx_fields = CTX_FIELDS.get(skill_mode, [])
        self.ctx_idx = 0
        self._prompt_next_ctx_field()

    def _prompt_next_ctx_field(self) -> None:
        if self.ctx_idx >= len(self.ctx_fields):
            self._run_skill()
            return
        _, prompt_text, _ = self.ctx_fields[self.ctx_idx]
        self._log_write(f"[bold]{prompt_text}[/bold]")
        self._set_status(prompt_text)
        self._enable_input(placeholder=prompt_text)

    # ------------------------------------------------------------------
    # Input handling
    # ------------------------------------------------------------------

    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        event.input.value = ""

        if self.mode == "gathering":
            _, _, default = self.ctx_fields[self.ctx_idx]
            value = text or default
            self.ctx[self.ctx_fields[self.ctx_idx][0]] = value
            self._log_write(f"[dim]  → {value}[/dim]")
            self.ctx_idx += 1
            self._prompt_next_ctx_field()

        elif self.mode == "interviewing":
            if text.lower() in ("exit", "quit", "q", "done"):
                self._end_skill()
                return
            self._log_write("")
            self._log_write(f"[bold green]▶  You:[/bold green]  {text}")
            self._log_write("")
            self.messages.append({"role": "user", "content": text})
            self.question_count += 1
            self._set_status("Claude is responding...")
            self.mode = "ai_responding"
            self._disable_input()
            self._stream_ai_response()

    # ------------------------------------------------------------------
    # Skill execution
    # ------------------------------------------------------------------

    def _run_skill(self) -> None:
        """All context collected -- fire the skill."""
        self.system_prompt = self.agent.build_system_prompt(self.current_skill, self.ctx)

        if self.current_skill == "answer_coach":
            q = self.ctx.get("question", "")
            a = self.ctx.get("answer", "")
            opener = f"Please analyze this interview answer.\n\nQuestion: {q}\n\nMy answer: {a}"
            self.messages = [{"role": "user", "content": opener}]
            self._kick_off_response(final=True)

        elif self.current_skill in ("question_gen", "company_research", "salary_prep"):
            self.messages = [{"role": "user", "content": "Please begin."}]
            self._kick_off_response(final=True)

        else:  # mock_interview
            self.messages = [{"role": "user", "content": "Please begin the interview. Ask your first question."}]
            self._kick_off_response(final=False)

    def _kick_off_response(self, final: bool) -> None:
        self.mode = "ai_responding"
        self._disable_input()
        self._set_status("Claude is responding...")
        self._stream_ai_response(final=final)

    # ------------------------------------------------------------------
    # Background streaming worker
    # ------------------------------------------------------------------

    @work(thread=True, exclusive=True, group="ai_stream")
    def _stream_ai_response(self, final: bool = False) -> None:
        """Stream Claude response on a background thread; post updates to UI."""
        # Record where this AI turn starts in the log
        turn_start_line = self._log_line_count

        self.call_from_thread(self._log_write, "[bold cyan]● Interviewer:[/bold cyan]")

        full_response = ""
        line_buf = ""

        def on_chunk(chunk: str) -> None:
            nonlocal full_response, line_buf
            full_response += chunk
            line_buf += chunk
            # Flush complete lines to the UI
            while "\n" in line_buf:
                line, line_buf = line_buf.split("\n", 1)
                self.call_from_thread(self._log_write, line)

        try:
            self.agent.chat(self.messages, self.system_prompt, on_chunk=on_chunk)
        except Exception as exc:
            self.call_from_thread(self._log_write, f"[bold red]Error: {exc}[/bold red]")
            self.call_from_thread(self._end_skill)
            return

        # Flush remaining buffer
        if line_buf:
            self.call_from_thread(self._log_write, line_buf)

        self.call_from_thread(self._log_write, "")
        self.messages.append({"role": "assistant", "content": full_response})

        # Extract and push talking points
        points = extract_talking_points(full_response)
        self.call_from_thread(self._update_talking_points, points, turn_start_line)

        # Decide next state
        lower = full_response.lower()
        is_final = final or self.question_count >= 5 or any(
            phrase in lower
            for phrase in ("overall readiness", "final assessment", "interview is complete", "good luck")
        )

        if is_final:
            self.call_from_thread(self._end_skill)
        else:
            self.call_from_thread(self._after_ai_turn)

    def _after_ai_turn(self) -> None:
        """Called after a non-final AI response -- wait for user's next answer."""
        self.mode = "interviewing"
        q_num = self.question_count + 1
        self._set_status(f"Q{q_num} — type your answer and press Enter  •  'exit' to end")
        self._enable_input(f"Your answer to Q{q_num}...")

    # ------------------------------------------------------------------
    # Session end
    # ------------------------------------------------------------------

    def _end_skill(self) -> None:
        self.mode = "menu"
        self._log_write("")
        self._log_write("[bold green]✓ Session complete.[/bold green]")

        try:
            saved = self.session_mgr.save(
                mode=self.current_skill,
                profile_name=self.profile.get("name", "unknown"),
                messages=self.messages,
                context=self.ctx,
            )
            self._log_write(f"[dim]Saved: {saved.name}[/dim]")
        except Exception:
            pass

        self._log_write("")
        self._set_mode_label("Interview Agent")
        self._set_status("Ctrl+1-5 to start a new skill  •  Ctrl+Q to quit")
        self._enable_input("Select a skill above (Ctrl+1-5) to begin...")
        self._refresh_history()

    # ------------------------------------------------------------------
    # Cancel action
    # ------------------------------------------------------------------

    def action_cancel(self) -> None:
        if self.mode not in ("menu", "ai_responding"):
            self._log_write("\n[yellow]Cancelled.[/yellow]")
            self._end_skill()

    def action_quit(self) -> None:
        self.exit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        from rich.console import Console
        from rich.panel import Panel

        Console().print(
            Panel(
                "[bold red]ANTHROPIC_API_KEY is not set.[/bold red]\n\n"
                "Add it to [cyan].env[/cyan] and re-run:\n"
                "  [cyan]python interview_agent.py[/cyan]",
                title="Setup Required",
                border_style="red",
            )
        )
        return

    InterviewApp().run()


if __name__ == "__main__":
    main()
