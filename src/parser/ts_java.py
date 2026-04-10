from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class ParsedJavaFile:
    path: Path
    source: str
    parsed: bool
    error: str | None = None


try:
    from tree_sitter import Language, Parser  # type: ignore
    import tree_sitter_java as tsjava  # type: ignore

    TREE_SITTER_AVAILABLE = True
except Exception:
    Language = None
    Parser = None
    tsjava = None
    TREE_SITTER_AVAILABLE = False


def _try_parse(source: str) -> tuple[bool, str | None]:
    if not TREE_SITTER_AVAILABLE or Parser is None or tsjava is None:
        return False, "tree-sitter-java not available"

    try:
        parser = Parser()
        raw_language = tsjava.language()
        language = raw_language
        if Language is not None and not isinstance(raw_language, Language):
            language = Language(raw_language)
        try:
            parser.language = language
        except Exception:
            parser.set_language(language)
        parser.parse(source.encode("utf-8", errors="ignore"))
        return True, None
    except Exception as exc:
        return False, str(exc)


def parse_java_file(path: Path) -> ParsedJavaFile:
    source = path.read_text(encoding="utf-8", errors="ignore")
    parsed, error = _try_parse(source)
    return ParsedJavaFile(path=path, source=source, parsed=parsed, error=error)


def parse_many(files: list[Path]) -> list[ParsedJavaFile]:
    parsed_files: list[ParsedJavaFile] = []
    for file_path in files:
        try:
            parsed_files.append(parse_java_file(file_path))
        except OSError as exc:
            parsed_files.append(ParsedJavaFile(path=file_path, source="", parsed=False, error=str(exc)))
    return parsed_files
