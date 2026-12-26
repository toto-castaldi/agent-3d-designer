"""Command line entry point: it parses arguments and delegates to the other modules."""

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from agent_3d_designer import active_project, model, projects, solidcraft, specs, status
from agent_3d_designer.errors import Agent3dError


def _new(args: argparse.Namespace) -> None:
    projects.validate_name(args.name)
    repository = projects.find_repository(Path.cwd())
    project = projects.create_project(repository, args.name)
    print(f"Creato il progetto {args.name} in {project}")
    print(f"Specifiche da compilare, in millimetri: {project / projects.SPECS_FILE}")


def _list(args: argparse.Namespace) -> None:
    found = status.list_projects(projects.find_repository(Path.cwd()))
    if not found:
        print(f"Nessun progetto in {projects.PROJECTS_DIR}/. Creane uno con: agent-3d new <nome>")
    unreadable = []
    for item in found:
        if isinstance(item, status.Unreadable):
            unreadable.append(f"{item.name}: {item.problem}")
            continue
        reason = f" ({item.status.reason})" if item.status.reason else ""
        print(f"{item.name} — {item.description or 'senza descrizione'}")
        print(f"  {item.status.state}{reason}")
    if unreadable:
        raise Agent3dError("\n- ".join(["progetti illeggibili:", *unreadable]))


def _use(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    active_project.set_active_project(root, args.name)
    print(f"Progetto attivo: {args.name}. Se un agente è aperto, riconnetti il server MCP.")


def _check_specs(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    confirmed_on = specs.check_project(active_project.project_folder(root, args.name))
    print(f"Specifiche di {args.name} complete e confermate il {confirmed_on}.")


def _confirm_specs(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    specs.confirm_project(active_project.project_folder(root, args.name), date.today())
    print(f"Conferma registrata nelle specifiche di {args.name}. Decade se cambiano.")


def _check_model(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    project = active_project.project_folder(root, args.name)
    measures = model.check_project(project)
    print(f"Parametri di {project / projects.SOURCE_FILE} uguali alle specifiche confermate:")
    for name, value in measures.items():
        print(f"- {name} = {value:g} mm")


def _render(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    print("Render del modello salvato, da aprire:")
    for image in model.render_project(active_project.project_folder(root, args.name)):
        print(f"- {image}")


def _check_cad(args: argparse.Namespace) -> None:
    print(f"SolidCraft {solidcraft.check_version()}: versione supportata.")


def _mcp(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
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

    list_ = commands.add_parser("list", help="elenca i progetti 3D con il loro stato")
    list_.set_defaults(run=_list)

    use = commands.add_parser("use", help="imposta il progetto 3D attivo")
    use.add_argument("name", metavar="nome", help="nome della cartella in projects/")
    use.set_defaults(run=_use)

    check_specs = commands.add_parser(
        "check-specs", help="controlla che le specifiche siano complete e confermate"
    )
    check_specs.add_argument("name", metavar="nome", help="nome della cartella in projects/")
    check_specs.set_defaults(run=_check_specs)

    confirm_specs = commands.add_parser(
        "confirm-specs", help="registra la conferma del maker su specifiche complete"
    )
    confirm_specs.add_argument("name", metavar="nome", help="nome della cartella in projects/")
    confirm_specs.set_defaults(run=_confirm_specs)

    check_model = commands.add_parser(
        "check-model", help="confronta i parametri del modello con le specifiche confermate"
    )
    check_model.add_argument("name", metavar="nome", help="nome della cartella in projects/")
    check_model.set_defaults(run=_check_model)

    render = commands.add_parser("render", help="crea le immagini PNG del modello salvato")
    render.add_argument("name", metavar="nome", help="nome della cartella in projects/")
    render.set_defaults(run=_render)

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
    except Agent3dError as error:
        print(f"Errore: {error}", file=sys.stderr)
        return 1
    return 0
