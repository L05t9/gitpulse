"""Core data collection and statistics for GitPulse. No network calls are made."""

from __future__ import annotations

import subprocess
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path


@dataclass(frozen=True)
class Commit:
    authored_at: datetime
    author: str
    email: str
    short_hash: str
    subject: str

    @property
    def day(self) -> date:
        return self.authored_at.date()


@dataclass(frozen=True)
class Period:
    start: date
    end: date
    label: str


@dataclass
class Summary:
    commits: list[Commit]
    days: Counter[date]
    authors: Counter[str]
    months: Counter[str]
    active_days: int
    longest_streak: int
    current_streak: int
    busiest_day: int


def read_commits(repo: Path) -> list[Commit]:
    """Read commit metadata through the local Git executable."""
    command = [
        "git", "-C", str(repo), "--no-pager", "log", "--all",
        "--format=%aI%x1f%an%x1f%ae%x1f%h%x1f%s",
    ]
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError as exc:
        raise RuntimeError("O executável 'git' não foi encontrado. Instale o Git e tente novamente.") from exc
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.strip() or "diretório inválido ou não é um repositório Git"
        raise RuntimeError(f"Não foi possível ler o repositório: {detail}") from exc

    commits: list[Commit] = []
    for line in result.stdout.splitlines():
        fields = line.split("\x1f", 4)
        if len(fields) != 5:
            continue
        authored_at, author, email, short_hash, subject = fields
        try:
            timestamp = datetime.fromisoformat(authored_at)
        except ValueError:
            continue
        commits.append(Commit(timestamp, author or "Autor desconhecido", email, short_hash, subject or "(sem mensagem)"))
    return commits


def choose_period(year: int | None, today: date | None = None, lang: str = "pt-BR") -> Period:
    today = today or date.today()
    if year is not None:
        start = date(year, 1, 1)
        end = date(year, 12, 31)
        label = str(year)
    else:
        start = today - timedelta(days=364)
        end = today
        label = "últimos 365 dias" if lang == "pt-BR" else "last 365 days"
    return Period(start, end, label)


def filter_commits(
    commits: list[Commit], period: Period, author_query: str | None = None
) -> list[Commit]:
    needle = author_query.casefold().strip() if author_query else None
    filtered = [
        commit for commit in commits
        if period.start <= commit.day <= period.end
        and (needle is None or needle in commit.author.casefold() or needle in commit.email.casefold())
    ]
    return sorted(filtered, key=lambda item: (item.authored_at, item.short_hash), reverse=True)


def _streaks(active: set[date], today: date) -> tuple[int, int]:
    if not active:
        return 0, 0
    longest = run = 0
    previous: date | None = None
    for day in sorted(active):
        run = run + 1 if previous is not None and day == previous + timedelta(days=1) else 1
        longest = max(longest, run)
        previous = day

    anchor = today if today in active else today - timedelta(days=1) if today - timedelta(days=1) in active else None
    current = 0
    while anchor is not None and anchor in active:
        current += 1
        anchor -= timedelta(days=1)
    return longest, current


def summarize(commits: list[Commit], today: date | None = None) -> Summary:
    today = today or date.today()
    days: Counter[date] = Counter(commit.day for commit in commits)
    authors: Counter[str] = Counter(commit.author for commit in commits)
    months: Counter[str] = Counter(commit.day.strftime("%Y-%m") for commit in commits)
    longest, current = _streaks(set(days), today)
    return Summary(
        commits=commits,
        days=days,
        authors=authors,
        months=months,
        active_days=len(days),
        longest_streak=longest,
        current_streak=current,
        busiest_day=max(days.values(), default=0),
    )


def demo_commits(today: date | None = None) -> list[Commit]:
    """Return a deterministic, fictional dataset for trying GitPulse."""
    today = today or date.today()
    people = [
        ("Ana Souza", "ana@example.test"),
        ("Caio Lima", "caio@example.test"),
        ("Ravi Costa", "ravi@example.test"),
    ]
    topics = [
        "feat: adiciona busca por tags", "fix: corrige paginação no celular",
        "docs: explica configuração local", "test: cobre casos de borda",
        "refactor: simplifica camada de cache", "feat: exporta relatório CSV",
        "perf: reduz consultas duplicadas", "chore: atualiza dependências",
        "fix: trata entrada vazia", "feat: adiciona tema escuro",
    ]
    commits: list[Commit] = []
    for offset in range(178, -1, -1):
        day = today - timedelta(days=offset)
        # A varied but repeatable rhythm: weekdays are busier, weekends quieter.
        weekday = day.weekday()
        if (offset * 7 + weekday * 3) % 5 == 0:
            continue
        count = 2 if weekday < 5 and offset % 4 == 0 else 1
        for slot in range(count):
            person = people[(offset + slot) % len(people)]
            hour = 9 + ((offset * 3 + slot * 5) % 10)
            timestamp = datetime(day.year, day.month, day.day, hour, 12 + (offset % 45)).astimezone()
            index = (offset + slot * 3) % len(topics)
            commits.append(Commit(timestamp, person[0], person[1], f"{(offset * 17 + slot * 31) % 0xFFFFFF:06x}", topics[index]))
    return sorted(commits, key=lambda item: item.authored_at, reverse=True)
