"""Command line entry point: it parses arguments and delegates to the other modules."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from agent_3d_designer import active_project, projects, solidcraft
from agent_3d_designer.errors import Agent3dError


def _new(args: argparse.Namespace) -> None:
    projects.validate_name(args.name)
    repository = projects.find_repository(Path.cwd())
    project = projects.create_project(repository, args.name)
    print(f"Creato il progetto {args.name} in {project}")
    print(f"Specifiche da compilare, in millimetri: {project / projects.SPECS_FILE}")


def _use(args: argparse.Namespace) -> None:
    root = active_project.find_repository_root(Path.cwd())
    active_project.set_active_project(root, args.name)
    print(f"Progetto attivo: {args.name}. Se un agente è aperto, riconnetti il server MCP.")


def _check_cad(args: argparse.Namespace) -> None:
    print(f"SolidCraft {solidcraft.check_version()}: versione supportata.")


def _mcp(args: argparse.Namespace) -> None:
    root = active_project.find_repository_root(Path.cwd())
    project = active_project.get_active_project(root)
    solidcraft.check_version()
    solidcraft.run_mcp_server(project, root)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-3d", description="Gestisce i progetti 3D e il collegamento a SolidCraft."
    )
    commands = parser.add_subparsers(title="comandi", required=True, metavar="<comando>")

    new = commands.add_parser("new", help="crea un progetto 3D in projects/<nome>/")
    new.add_argument("name", metavar="nome", help="per esempio staffa-mensola")
    new.set_defaults(run=_new)

    use = commands.add_parser("use", help="imposta il progetto 3D attivo")
    use.add_argument("name", metavar="nome", help="nome della cartella in projects/")
    use.set_defaults(run=_use)

    check_cad = commands.add_parser("check-cad", help="controlla la versione di SolidCraft")
    check_cad.set_defaults(run=_check_cad)

    mcp = commands.add_parser(
        "mcp", help="avvia SolidCraft per l'agente, limitato al progetto attivo"
    )
    mcp.set_defaults(run=_mcp)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.run(args)
    except (Agent3dError, projects.ProjectError) as error:
        print(f"Errore: {error}", file=sys.stderr)
        return 1
    return 0
