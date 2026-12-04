"""Validate and render completely before publishing a target tester."""
import json
import os
import re
from pathlib import Path
import tempfile

from .discovery import discover, validate_entrypoint

EXTENSIONS = {"python": "py", "javascript": "js", "typescript": "ts"}
MARKER = "BABEL_GOAT_CONFIG "


def generate(tests_dir, entrypoint, language):
    validate_entrypoint(entrypoint)
    cases = discover(tests_dir, entrypoint)
    config = {"version": 1, "entrypoint": entrypoint, "language": language}
    templates = Path(__file__).parent / "templates"
    template = "python_tester.py" if language == "python" else "node_tester.js"
    source = (templates / template).read_text(encoding="utf-8")
    config_json = json.dumps(config, ensure_ascii=True, separators=(",", ":"))
    cases_json = json.dumps(cases, ensure_ascii=True, separators=(",", ":"))
    substitutions = {"CONFIG_JSON": config_json, "CONFIG_LITERAL": repr(config_json),
                     "CASES_LITERAL": repr(cases_json), "CASES_JSON": cases_json,
                     "VALUE_CODEC_SOURCE": (Path(__file__).parent / "values.py").read_text(encoding="utf-8"),
                     "GRAPH_CODEC_SOURCE": (Path(__file__).parent / "graph.py").read_text(encoding="utf-8").replace("from .values import decode_value, encode_value", "")}
    source = re.sub(r"__(CONFIG_JSON|CONFIG_LITERAL|CASES_LITERAL|CASES_JSON|VALUE_CODEC_SOURCE|GRAPH_CODEC_SOURCE)__",
                    lambda match: substitutions[match.group(1)], source)
    target = Path(tests_dir) / ("tester." + EXTENSIONS[language])
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         prefix=".babel-goat-", dir=target.parent,
                                         delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(source)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return target


def read_config(tester, language):
    with Path(tester).open(encoding="utf-8") as stream:
        header = [stream.readline() for _ in range(3)]
    matches = [line.split(MARKER, 1)[1].strip() for line in header if MARKER in line]
    if len(matches) != 1:
        raise ValueError("tester is not a generated Babel Code Goat artifact")
    config = json.loads(matches[0])
    if not isinstance(config, dict) or config.get("version") != 1 or config.get("language") != language:
        raise ValueError("tester metadata does not match target language")
    validate_entrypoint(config.get("entrypoint"))
    return config


def existing_config(tests_dir, language):
    """Read available binding metadata without changing error-path discovery effects."""
    if language not in EXTENSIONS:
        return None
    tester = Path(tests_dir) / ("tester." + EXTENSIONS[language])
    try:
        return read_config(tester, language) if tester.is_file() else None
    except (OSError, ValueError, TypeError, KeyError):
        return None
