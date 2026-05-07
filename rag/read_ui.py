"""Rich-based terminal UI for `rag read` (steps, prompts, spinners)."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Iterator

from rich.console import Console, Group
from rich.markup import escape
from rich.panel import Panel
from rich.text import Text


@dataclass
class StepState:
    completed: set[str] = field(default_factory=set)
    current: str | None = None

    def reset_turn(self) -> None:
        self.completed.clear()
        self.current = None


_STEPS: tuple[tuple[str, str], ...] = (
    ("query", "Запит"),
    ("clarify", "Уточнення"),
    ("thinking", "Thinking"),
    ("answer", "Відповідь"),
)


class ReadUI:
    def __init__(self) -> None:
        self.console = Console(force_terminal=None, soft_wrap=True)

    def welcome(self) -> None:
        self.console.print()
        self.console.print(
            Panel.fit(
                "[bold]Інтерактивний RAG[/] — підказки: [dim]/help · /exit[/]",
                title="[bold]RAG read[/]",
                border_style="blue",
            )
        )
        self.console.print()

    def _render_stepper(self, state: StepState, subtitle: str = "") -> None:
        cells: list[str] = []
        for key, label in _STEPS:
            if key in state.completed:
                cells.append(f"[green]✓[/] [dim]{label}[/]")
            elif key == state.current:
                cells.append(f"[bold yellow]▶[/] [bold]{label}[/]")
            else:
                cells.append(f"[dim]○ {label}[/]")
        line = Text.from_markup("    ".join(cells))
        body: Group | Text = Group(line, Text.from_markup(subtitle)) if subtitle else line
        self.console.print(
            Panel.fit(
                body,
                title="[bold]RAG read[/]",
                border_style="blue",
                padding=(0, 1),
            )
        )

    def set_phase(self, state: StepState, phase: str, *, subtitle: str = "") -> None:
        state.current = phase
        self._render_stepper(state, subtitle=subtitle)

    def complete_phase(self, state: StepState, phase: str) -> None:
        state.completed.add(phase)
        if state.current == phase:
            state.current = None

    def start_new_turn(self, state: StepState) -> None:
        state.reset_turn()

    def read_main_query(self, state: StepState) -> str:
        self.set_phase(
            state, "query", subtitle="[dim]Введіть питання до бази знань або команду (/help)[/]"
        )
        self.console.print()
        return self.console.input("[bold cyan]› [/]").rstrip("\n")

    def prompt_clarify(self, state: StepState, question: str) -> str:
        self.set_phase(
            state,
            "clarify",
            subtitle="[dim]Службове питання моделі (не з індексу). Enter — пропустити[/]",
        )
        self.console.print()
        self.console.print(
            Panel(escape(question), border_style="yellow", title="Уточнення")
        )
        return self.console.input("[bold yellow]› [/]").rstrip("\n")

    def show_search_line(self, search_query: str, *, max_len: int = 280) -> None:
        q = search_query.replace("\n", " ").strip()
        if len(q) > max_len:
            q = q[: max_len - 1] + "…"
        self.console.print(
            f"[dim]Пошук (ембедінг):[/] [italic]{escape(q)}[/]",
            highlight=False,
        )
        self.console.print()

    @contextmanager
    def thinking(self, message: str = "Пошук у Qdrant, збір документів…") -> Iterator[None]:
        self.console.print()
        with self.console.status(f"[bold yellow]Thinking[/] — {message}", spinner="dots"):
            yield
        self.console.print()

    @contextmanager
    def generating_answer(self, message: str = "Модель формує відповідь…") -> Iterator[None]:
        with self.console.status(f"[bold green]Generating answer[/] — {message}", spinner="dots"):
            yield

    def print_answer(self, reply: str) -> None:
        self.console.print()
        self.console.rule("[bold green]Відповідь[/]", style="green")
        self.console.print(reply, highlight=False)
        self.console.print()

    def print_info(self, msg: str) -> None:
        self.console.print(f"[dim]{msg}[/]")

    def print_help(self) -> None:
        self.console.print(
            Panel.fit(
                "[bold]Кроки:[/] Запит → Уточнення (за потреби) → Thinking (пошук/контекст) → Відповідь\n"
                "[dim]/help · /clear · /debug · /exit[/]",
                title="Довідка",
                border_style="cyan",
            )
        )


def quiet_rag_loggers_for_ui() -> None:
    """Avoid INFO lines breaking Rich layout during spinners."""
    import logging

    for name in (
        "rag.context_budget",
        "rag.assemble",
        "rag.retrieve",
        "rag.read_map_reduce",
        "httpx",
        "httpcore",
        "urllib3",
    ):
        logging.getLogger(name).setLevel(logging.WARNING)
