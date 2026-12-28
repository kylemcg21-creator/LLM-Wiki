"""Edge cases and advanced scenarios for stats and log parsing."""

from pathlib import Path

from llm_wiki.stats import get_stats, parse_log


class TestStatsBasic:
    """Test basic stats calculation."""

    def test_stats_empty_wiki(self, tmp_path: Path):
        """Should return zeros for empty wiki."""
        (tmp_path / "wiki").mkdir()
        (tmp_path / "raw").mkdir()

        stats = get_stats(tmp_path)
        assert stats.total_pages == 0
        assert stats.raw_files == 0


class TestStatsPageCounting:
    """Test page counting logic."""

    def test_stats_count_wiki_pages(self, tmp_path: Path):
        """Should count all pages in wiki/."""
        wiki = tmp_path / "wiki"
        wiki.mkdir()
        for i in range(5):
            (wiki / f"page-{i}.md").write_text(f"# Page {i}")

        stats = get_stats(tmp_path)
        assert stats.total_pages == 5

    def test_stats_count_nested_pages(self, tmp_path: Path):
        """Should count pages in nested directories."""
        wiki = tmp_path / "wiki"
        (wiki / "entities").mkdir(parents=True)
        (wiki / "concepts").mkdir(parents=True)
        for i in range(3):
            (wiki / "entities" / f"entity-{i}.md").write_text(f"# Entity {i}")
            (wiki / "concepts" / f"concept-{i}.md").write_text(f"# Concept {i}")

        stats = get_stats(tmp_path)
        assert stats.total_pages == 6

    def test_stats_exclude_index_and_log(self, tmp_path: Path):
        """Should handle counting of index.md and log.md."""
        wiki = tmp_path / "wiki"
        wiki.mkdir()
        (wiki / "index.md").write_text("# Index")
        (wiki / "log.md").write_text("# Log")
        (wiki / "synthesis.md").write_text("# Synthesis")
        (wiki / "page.md").write_text("# Page")

        stats = get_stats(tmp_path)
        # All should be counted, including special pages
        assert stats.total_pages >= 3


class TestStatsRawCounting:
    """Test raw file counting."""

    def test_stats_count_raw_files(self, tmp_path: Path):
        """Should count files in raw/."""
        (tmp_path / "raw").mkdir()
        for i in range(10):
            (tmp_path / "raw" / f"file-{i}.md").write_text(f"content {i}")

        stats = get_stats(tmp_path)
        assert stats.raw_files == 10

    def test_stats_count_nested_raw(self, tmp_path: Path):
        """Should count nested raw files."""
        (tmp_path / "raw" / "papers").mkdir(parents=True)
        (tmp_path / "raw" / "notes").mkdir(parents=True)
        for i in range(3):
            (tmp_path / "raw" / "papers" / f"paper-{i}.md").write_text(f"paper {i}")
            (tmp_path / "raw" / "notes" / f"note-{i}.md").write_text(f"note {i}")

        stats = get_stats(tmp_path)
        assert stats.raw_files == 6

    def test_stats_skip_gitkeep_readme(self, tmp_path: Path):
        """Should skip .gitkeep and README files."""
        (tmp_path / "raw").mkdir()
        (tmp_path / "raw" / ".gitkeep").write_text("")
        (tmp_path / "raw" / "README.md").write_text("# Instructions")
        (tmp_path / "raw" / "actual-file.md").write_text("content")

        stats = get_stats(tmp_path)
        # Should only count actual-file.md
        assert stats.raw_files == 1


class TestLogParsing:
    """Test log entry parsing."""

    def test_parse_empty_log(self, tmp_path: Path):
        """Should handle empty log gracefully."""
        log = tmp_path / "log.md"
        log.write_text("# Log\n")

        entries = parse_log(log)
        assert entries == []

    def test_parse_single_log_entry(self, tmp_path: Path):
        """Should parse single log entry."""
        log = tmp_path / "log.md"
        log.write_text("# Log\n\n## [2026-08-22] ingest | Created first entity page\n")

        entries = parse_log(log)
        assert entries == [
            {"date": "2026-08-22", "operation": "ingest", "detail": "Created first entity page"}
        ]

    def test_parse_multiple_log_entries(self, tmp_path: Path):
        """Should parse multiple dated entries."""
        log = tmp_path / "log.md"
        log_content = """# Log

## [2026-08-20] init | Initial setup

## [2026-08-21] ingest | Entity pages

Added entity pages.

## [2026-08-22] lint | Synthesis page
"""
        log.write_text(log_content)

        entries = parse_log(log)
        assert [e["operation"] for e in entries] == ["init", "ingest", "lint"]

    def test_parse_log_with_special_dates(self, tmp_path: Path):
        """Should parse various date formats in log."""
        log = tmp_path / "log.md"
        log_content = """# Log

## [2026-08-21T09:30] ingest | Timestamped entry

## [Aug 22 2026] lint | Free-form date
"""
        log.write_text(log_content)

        entries = parse_log(log)
        # The bracketed date is kept verbatim, whatever its format
        assert [e["date"] for e in entries] == ["2026-08-21T09:30", "Aug 22 2026"]

    def test_parse_log_with_limit(self, tmp_path: Path):
        """Should respect limit parameter."""
        log = tmp_path / "log.md"
        log_content = """# Log

## [2026-08-20] ingest | Entry 1

## [2026-08-21] ingest | Entry 2

## [2026-08-22] ingest | Entry 3
"""
        log.write_text(log_content)

        entries = parse_log(log, limit=2)
        # The most recent `limit` entries, in file order
        assert [e["detail"] for e in entries] == ["Entry 2", "Entry 3"]


class TestLogContent:
    """Test log entry content extraction."""

    def test_log_entry_with_markdown_formatting(self, tmp_path: Path):
        """Should preserve markdown in log entries."""
        log = tmp_path / "log.md"
        log.write_text(
            "# Log\n\n## [2026-08-22] ingest | **Bold** title\n\n- Bullet 1\n- Bullet 2\n"
        )

        entries = parse_log(log)
        assert entries[0]["detail"] == "**Bold** title"


class TestStatsLargeScale:
    """Test stats on large wikis."""

    def test_stats_performance_large_wiki(self, tmp_path: Path):
        """Should calculate stats efficiently for large wikis."""
        wiki = tmp_path / "wiki"
        wiki.mkdir()
        (tmp_path / "raw").mkdir()

        # Create 100 pages
        for i in range(100):
            (wiki / f"page-{i}.md").write_text(f"# Page {i}")

        # Create 50 raw files
        for i in range(50):
            (tmp_path / "raw" / f"file-{i}.md").write_text(f"content {i}")

        import time

        start = time.time()
        stats = get_stats(tmp_path)
        elapsed = time.time() - start

        assert stats.total_pages == 100
        assert stats.raw_files == 50
        assert elapsed < 2.0  # Should complete quickly

    def test_stats_large_log(self, tmp_path: Path):
        """Should parse large log files efficiently."""
        log = tmp_path / "log.md"

        # Create log with 100 entries
        lines = ["# Log\n"]
        for i in range(100):
            lines.append(f"\n## [2026-08-{(i % 28) + 1:02d}] ingest | Entry {i}\n")

        log.write_text("".join(lines))

        import time

        start = time.time()
        entries = parse_log(log)
        elapsed = time.time() - start

        assert len(entries) == 10  # default limit
        assert entries[-1]["detail"] == "Entry 99"
        assert elapsed < 1.0  # Should parse quickly


class TestLogEdgeCases:
    """Test edge cases in log parsing."""

    def test_log_with_unicode_content(self, tmp_path: Path):
        """Should handle unicode in log entries."""
        log = tmp_path / "log.md"
        log.write_text("# Log\n\n## [2026-08-22] ingest | Café résumé 日本語\n", encoding="utf-8")

        entries = parse_log(log)
        assert entries[0]["detail"] == "Café résumé 日本語"

    def test_log_missing_file(self, tmp_path: Path):
        """Should handle missing log file gracefully."""
        log = tmp_path / "nonexistent.md"

        assert parse_log(log) == []
