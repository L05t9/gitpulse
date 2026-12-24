from __future__ import annotations

import tempfile
import subprocess
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

from gitpulse.cli import main
from gitpulse.core import Commit, Period, choose_period, filter_commits, read_commits, summarize
from gitpulse.render import render_report


class CoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.commits = [
            Commit(datetime(2025, 1, 1, 10, tzinfo=timezone.utc), "Ana", "ana@example.test", "a1", "start"),
            Commit(datetime(2025, 1, 2, 10, tzinfo=timezone.utc), "Ana", "ana@example.test", "a2", "second"),
            Commit(datetime(2025, 1, 2, 11, tzinfo=timezone.utc), "Beto", "beto@example.test", "b1", "pair"),
            Commit(datetime(2025, 1, 5, 10, tzinfo=timezone.utc), "Ana", "ana@example.test", "a3", "later"),
            Commit(datetime(2024, 12, 31, 10, tzinfo=timezone.utc), "Ana", "ana@example.test", "old", "outside"),
        ]

    def test_reads_commit_from_real_temporary_repository(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = Path(temp_dir)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "-c", "user.name=Test Author", "-c", "user.email=test@example.test",
                 "commit", "--allow-empty", "-m", "first local commit"],
                check=True, capture_output=True, text=True,
            )
            commits = read_commits(repo)
        self.assertEqual(len(commits), 1)
        self.assertEqual(commits[0].author, "Test Author")
        self.assertEqual(commits[0].email, "test@example.test")
        self.assertEqual(commits[0].subject, "first local commit")

    def test_calendar_year_and_author_filter(self) -> None:
        period = choose_period(2025, today=date(2025, 3, 1))
        selected = filter_commits(self.commits, period, "ANA@EXAMPLE")
        self.assertEqual([item.short_hash for item in selected], ["a3", "a2", "a1"])
        self.assertEqual(period.start, date(2025, 1, 1))
        self.assertEqual(period.end, date(2025, 12, 31))

    def test_summary_counts_days_and_streaks(self) -> None:
        selected = filter_commits(self.commits, Period(date(2025, 1, 1), date(2025, 1, 31), "2025"))
        result = summarize(selected, today=date(2025, 1, 5))
        self.assertEqual(len(result.commits), 4)
        self.assertEqual(result.active_days, 3)
        self.assertEqual(result.days[date(2025, 1, 2)], 2)
        self.assertEqual(result.longest_streak, 2)
        self.assertEqual(result.current_streak, 1)
        self.assertEqual(result.busiest_day, 2)
        self.assertEqual(result.authors["Ana"], 3)

    def test_empty_summary_is_safe(self) -> None:
        result = summarize([], today=date(2025, 1, 1))
        self.assertEqual((result.active_days, result.longest_streak, result.current_streak, result.busiest_day), (0, 0, 0, 0))

    def test_html_escapes_untrusted_git_fields_and_omits_email(self) -> None:
        commit = Commit(datetime(2025, 2, 1, tzinfo=timezone.utc), "<Ana>", "secret@example.test", "abc", "<script>alert(1)</script>")
        period = Period(date(2025, 1, 1), date(2025, 12, 31), "2025")
        report = render_report(summarize([commit], today=date(2025, 2, 1)), period, "<repo>", "pt-BR", "secret@example.test")
        self.assertIn("&lt;repo&gt;", report)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", report)
        self.assertNotIn("<script>alert(1)</script>", report)
        self.assertNotIn("secret@example.test", report)
        self.assertIn("offline", report)
        self.assertIn("filtro por autor", report)

    def test_demo_cli_generates_standalone_html(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "nested" / "demo.html"
            status = main(["--demo", "--output", str(target)])
            self.assertEqual(status, 0)
            self.assertTrue(target.exists())
            content = target.read_text(encoding="utf-8")
            self.assertIn("<!doctype html>", content.lower())
            self.assertIn("Projeto de demonstração", content)
            self.assertIn("feat:", content)
            self.assertNotIn("example.test", content)


if __name__ == "__main__":
    unittest.main()
