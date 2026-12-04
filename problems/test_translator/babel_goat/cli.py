"""Public arguments and the single-line JSON result contract."""
import argparse
import json
import math
import sys

from .discovery import DiscoveryError, discover
from .execution import error_result, run_tests
from .generation import EXTENSIONS, existing_config, generate


class UsageError(ValueError):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def parser():
    root = Parser(prog="babel_code_goat", add_help=False)
    commands = root.add_subparsers(dest="command", required=True, parser_class=Parser)
    generator = commands.add_parser("generate", add_help=False)
    generator.add_argument("tests_dir")
    generator.add_argument("--entrypoint", required=True)
    generator.add_argument("--lang", required=True)
    runner = commands.add_parser("test", add_help=False)
    runner.add_argument("solution_path")
    runner.add_argument("tests_dir")
    runner.add_argument("--lang", required=True)
    runner.add_argument("--timeout", type=float, default=30.0)
    runner.add_argument("--tol", type=float, default=0.0)
    return root


def emit(result):
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
    return {"pass": 0, "fail": 1, "error": 2}[result["status"]]


def usage_failure(argv, message):
    print(message, file=sys.stderr)
    if argv and argv[0] == "test":
        ids = []
        if len(argv) >= 3:
            try:
                language = None
                for index, value in enumerate(argv):
                    if value == "--lang" and index + 1 < len(argv):
                        language = argv[index + 1]
                    elif value.startswith("--lang="):
                        language = value.split("=", 1)[1]
                config = existing_config(argv[2], language)
                ids = [case["id"] for case in discover(argv[2], config["entrypoint"] if config else None)]
            except DiscoveryError:
                pass
        return emit(error_result(ids))
    return 2


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = parser().parse_args(argv)
        if args.lang not in EXTENSIONS:
            raise UsageError("language must be python, javascript or typescript")
        if args.command == "generate":
            generate(args.tests_dir, args.entrypoint, args.lang)
            return 0
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise UsageError("timeout must be a finite positive number")
        if math.isnan(args.tol) or args.tol < 0:
            raise UsageError("tolerance must be a nonnegative number other than NaN")
        return emit(run_tests(args.solution_path, args.tests_dir, args.lang, args.timeout, args.tol))
    except (UsageError, DiscoveryError, OSError, ValueError, TypeError) as exc:
        return usage_failure(argv, str(exc))
