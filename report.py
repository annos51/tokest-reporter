"""Walk a tree and total the per-file token estimates."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator, List, Sequence, Tuple

from estimator import DEFAULT_MODEL, Estimate, estimate_file

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".mypy_cache"}
DEFAULT_EXTENSIONS: Tuple[str, ...] = (
    ".py",
    ".md",
    ".txt",
    ".json",
    ".toml",
    ".yml",
    ".yaml",
    ".sh",
    ".cfg",
)


@dataclass
class FileRow:
    path: str
    estimate: Estimate


@dataclass
class Report:
    model: str
    rows: List[FileRow] = field(default_factory=list)

    @property
    def total_tokens(self) -> int:
        return sum(row.estimate.tokens for row in self.rows)

    @property
    def total_chars(self) -> int:
        return sum(row.estimate.chars for row in self.rows)

    def sorted_rows(self) -> List[FileRow]:
        return sorted(self.rows, key=lambda row: (-row.estimate.tokens, row.path))

    def as_dict(self) -> dict:
        return {
            "model": self.model,
            "files": [
                {"path": row.path, **row.estimate.as_dict()}
                for row in self.sorted_rows()
            ],
            "totals": {
                "tokens": self.total_tokens,
                "chars": self.total_chars,
                "files": len(self.rows),
            },
        }


def iter_files(
    targets: Sequence[str],
    extensions: Sequence[str] = DEFAULT_EXTENSIONS,
    include_all: bool = False,
) -> Iterator[Path]:
    """Yield candidate files once each, skipping known noise directories."""
    seen = set()
    allowed = {ext.lower() for ext in extensions}
    for target in targets:
        path = Path(target)
        if path.is_file():
            candidates: Iterable[Path] = [path]
        elif path.is_dir():
            candidates = sorted(p for p in path.rglob("*") if p.is_file())
        else:
            continue
        for candidate in candidates:
            if any(part in SKIP_DIRS for part in candidate.parts):
                continue
            if not include_all and candidate.suffix.lower() not in allowed:
                continue
            resolved = candidate.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            yield candidate


def build_report(
    targets: Sequence[str],
    model: str = DEFAULT_MODEL,
    extensions: Sequence[str] = DEFAULT_EXTENSIONS,
    include_all: bool = False,
) -> Report:
    report = Report(model=model)
    for path in iter_files(targets, extensions=extensions, include_all=include_all):
        report.rows.append(
            FileRow(path=str(path), estimate=estimate_file(path, model=model))
        )
    return report


def format_table(report: Report, top: int | None = None) -> str:
    rows = report.sorted_rows()
    if top is not None:
        rows = rows[:top]
    width = max([len("file")] + [len(row.path) for row in rows])
    lines = [f"{'file'.ljust(width)}  {'tokens':>7}  {'chars':>7}"]
    lines.append(f"{'-' * width}  {'-' * 7}  {'-' * 7}")
    for row in rows:
        lines.append(
            f"{row.path.ljust(width)}  {row.estimate.tokens:>7}  {row.estimate.chars:>7}"
        )
    lines.append(
        f"{'total'.ljust(width)}  {report.total_tokens:>7}  {report.total_chars:>7}"
    )
    return "\n".join(lines)
