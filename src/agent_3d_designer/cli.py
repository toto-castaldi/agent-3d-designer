"""Command line entry point: it parses arguments and delegates to the other modules."""

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from agent_3d_designer import (
    active_project,
    exports,
    model,
    projects,
    showcase,
    solidcraft,
    specs,
    status,
    updates,
    verification,
)
from agent_3d_designer.errors import Agent3dError


def _new(args: argparse.Namespace) -> None:
    projects.validate_name(args.name)
    repository = projects.find_repository(Path.cwd())
    project = projects.create_project(repository, args.name)
    print(f"Creato il progetto {args.name} in {project}")
    print(f"Specifiche da compilare, in millimetri e gradi: {project / projects.SPECS_FILE}")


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
        print(f"- {name} = {value}")


def _render(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    print("Render del modello salvato, da aprire:")
    for image in model.render_project(active_project.project_folder(root, args.name)):
        print(f"- {image}")


def _verify(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    project = active_project.project_folder(root, args.name)
    report = verification.verify_project(project)
    _print_report(report, project)
    if not report.only_renders_missing:
        raise Agent3dError("verifica non superata.")
    print("Verifica non ancora superata: guarda i render e registra l'esito con review-renders:")
    for image in model.render_paths(project):
        print(f"- {image}")


def _review_renders(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    project = active_project.project_folder(root, args.name)
    report = verification.review_renders(project, args.passed, args.reason)
    _print_report(report, project)
    if not report.passed:
        raise Agent3dError("verifica non superata.")
    print("Verifica superata. Decade se cambiano specifiche o modello.")


def _export(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    project = active_project.project_folder(root, args.name)
    exported = exports.export_project(project)
    print("File esportati dal modello verificato, riletti e confrontati con il modello:")
    for item in exported:
        size = " x ".join(f"{value:.6g}" for value in item.size)
        print(f"- {item.path} ({item.body}: {size} mm, {item.volume:.6g} mm³)")


def _showcase_publish(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    active_project.project_folder(root, args.name)
    if showcase.publish(root, args.name, args.photo or [], args.title, args.description):
        print(f"Voce {args.name} pubblicata su main: il sito si aggiorna in qualche minuto.")
    else:
        print(f"La voce {args.name} è già aggiornata: nessun commit.")


def _showcase_build(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    entries = showcase.build_site(root, args.owner or showcase.origin_owner(root), args.output)
    print(f"Sito creato in {args.output}, progetti: {len(entries)}")


def _print_report(report: verification.Report, project: Path) -> None:
    print(f"Rapporto in {project / verification.VERIFICATION_FILE}:")
    for item in report.checks:
        line = f"- {item.name}: {item.outcome}"
        if item.expected is not None:
            measured = "nessuno"
            if item.measured is not None:
                measured = specs.with_unit(f"{item.measured:.6g}", item.unit)
            expected = specs.with_unit(f"{item.expected:g} ± {item.tolerance:g}", item.unit)
            line += f" — atteso {expected}, misurato {measured}"
        details = "; ".join(filter(None, (item.description, item.query, item.reason)))
        print(f"{line} ({details})")


def _check_cad(args: argparse.Namespace) -> None:
    print(f"SolidCraft {solidcraft.check_version()}: versione supportata.")


def _update_tools(args: argparse.Namespace) -> None:
    root = projects.find_repository(Path.cwd())
    folder = solidcraft.state_folder()
    if args.enabled is not None:
        updates.set_enabled(folder, args.enabled)
        print(f"Aggiornamento all'avvio {'attivato' if args.enabled else 'disattivato'}.")
    elif args.startup:
        messages = updates.start_session(root, folder)
        if messages:
            is_hook = args.startup == "claude-hook"
            print(updates.claude_hook_output(messages) if is_hook else "\n".join(messages))
    else:
        if args.retry:
            updates.forget_rejected(folder)
        if not updates.update_all(root, folder, updates.log_line):
            print("Un altro aggiornamento è già in corso.")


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

    verify = commands.add_parser(
        "verify", help="misura il modello, lo confronta con le specifiche e scrive il rapporto"
    )
    verify.add_argument("name", metavar="nome", help="nome della cartella in projects/")
    verify.set_defaults(run=_verify)

    review = commands.add_parser(
        "review-renders", help="registra nel rapporto l'esito dell'esame dei render"
    )
    review.add_argument("name", metavar="nome", help="nome della cartella in projects/")
    outcome = review.add_mutually_exclusive_group(required=True)
    outcome.add_argument(
        "--passed", action="store_true", help="i render mostrano il pezzo descritto"
    )
    outcome.add_argument(
        "--failed", dest="passed", action="store_false", help="qualcosa non corrisponde"
    )
    review.add_argument("--reason", required=True, metavar="motivo", help="che cosa si vede")
    review.set_defaults(run=_review_renders)

    export = commands.add_parser(
        "export", help="esporta il modello verificato in STL, 3MF e STEP nella cartella exports/"
    )
    export.add_argument("name", metavar="nome", help="nome della cartella in projects/")
    export.set_defaults(run=_export)

    publish = commands.add_parser(
        "showcase-publish",
        help="aggiunge o aggiorna un progetto stampato nella vetrina, con commit e push su main",
    )
    publish.add_argument("name", metavar="nome", help="nome della cartella in projects/")
    publish.add_argument(
        "--photo",
        type=Path,
        action="append",
        metavar="file",
        help="foto, ripetibile nell'ordine in cui mostrarle; se manca restano quelle attuali",
    )
    publish.add_argument("--title", required=True, metavar="titolo")
    publish.add_argument("--description", required=True, metavar="testo")
    publish.set_defaults(run=_showcase_publish)

    build = commands.add_parser("showcase-build", help="genera il sito della vetrina")
    build.add_argument("output", type=Path, metavar="cartella", help="cartella nuova o vuota")
    build.add_argument("--owner", metavar="account", help="account GitHub; di norma da origin")
    build.set_defaults(run=_showcase_build)

    check_cad = commands.add_parser("check-cad", help="controlla la versione di SolidCraft")
    check_cad.set_defaults(run=_check_cad)

    update = commands.add_parser(
        "update-tools",
        help="aggiorna SolidCraft, se supera i test di integrazione, e Blender",
    )
    how = update.add_mutually_exclusive_group()
    how.add_argument(
        "--startup",
        choices=("text", "claude-hook"),
        help="usato all'avvio degli agenti: dà gli avvisi e lavora in background",
    )
    how.add_argument("--retry", action="store_true", help="riprova anche le versioni non adottate")
    how.add_argument(
        "--enable", dest="enabled", action="store_true", help="riattiva l'aggiornamento all'avvio"
    )
    how.add_argument(
        "--disable", dest="enabled", action="store_false", help="disattiva quello all'avvio"
    )
    update.set_defaults(run=_update_tools, enabled=None)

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
