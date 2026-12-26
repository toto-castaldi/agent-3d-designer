"""Entry point of the agent-3d command: it only parses arguments and reports results."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from agent_3d_designer import projects


def _new(args: argparse.Namespace) -> int:
    projects.validate_name(args.name)
    repository = projects.find_repository(Path.cwd())
    project = projects.create_project(repository, args.name)
    print(f"Creato il progetto {args.name} in {project}")
    print(f"Specifiche da compilare, in millimetri: {project / projects.SPECS_FILE}")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent-3d", description="Gestisce i progetti 3D.")
    commands = parser.add_subparsers(title="comandi", required=True, metavar="COMANDO")

    new = commands.add_parser("new", help="crea un progetto 3D in projects/<nome>/")
    new.add_argument("name", metavar="nome", help="per esempio staffa-mensola")
    new.set_defaults(run=_new)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        exit_code: int = args.run(args)
    except projects.ProjectError as error:
        print(f"Errore: {error}", file=sys.stderr)
        return 1
    return exit_code
