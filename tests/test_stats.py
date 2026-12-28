from pathlib import Path

from llm_wiki.stats import get_stats, parse_log


def test_get_stats_demo():
    root = Path(__file__).resolve().parents[1] / "examples" / "demo"
    stats = get_stats(root)
    assert stats.total_pages >= 10
    assert stats.sources >= 2
    assert stats.raw_files >= 2
    assert stats.log_entries >= 3


def test_parse_log_order():
    log = Path(__file__).resolve().parents[1] / "examples" / "demo" / "wiki" / "log.md"
    entries = parse_log(log, limit=2)
    assert len(entries) == 2
    assert entries[-1]["operation"] == "ingest"
    assert "qmd" in entries[-1]["detail"].lower()


def test_parse_log_hyphenated_operation(tmp_path: Path):
    # AGENTS.md tells agents to log filed answers as "answer-filed".
    log = tmp_path / "log.md"
    log.write_text(
        "# Log\n\n"
        "## [2026-08-20] ingest | Source A\n\n"
        "## [2026-08-21] answer-filed | Why does X beat Y?\n\n"
        "## [2026-08-22] lint | 2 issues found, 2 fixed\n",
        encoding="utf-8",
    )
    entries = parse_log(log)
    assert [e["operation"] for e in entries] == ["ingest", "answer-filed", "lint"]
    assert entries[1]["detail"] == "Why does X beat Y?"


def test_get_stats_counts_answer_filed(tmp_path: Path):
    (tmp_path / "wiki").mkdir()
    (tmp_path / "wiki" / "log.md").write_text(
        "# Log\n\n## [2026-08-20] init | Scaffold\n\n## [2026-08-21] answer-filed | Q\n",
        encoding="utf-8",
    )
    assert get_stats(tmp_path).log_entries == 2
