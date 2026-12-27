"""Showcase of the printed projects: entries, static page and publication on main."""

import html
import io
import json
import re
import subprocess
import tempfile
import tomllib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from PIL import Image, ImageCms, ImageOps

from agent_3d_designer import exports, model, solidcraft, status
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import PROJECTS_DIR

SHOWCASE_DIR = "showcase"
ENTRY_FILE = "entry.toml"
PHOTO_FILE = "photo.jpg"
RENDER_FILE = "render.jpg"
MODEL_FILE = "model.glb"
# Every entry shows all of them.
VIEW_FILES = (PHOTO_FILE, RENDER_FILE, MODEL_FILE)
RENDER_VIEW = "iso"
# Served by the site itself, so that visitors contact no other service.
VIEWER_FILES = ("model-viewer.min.js", "model-viewer.LICENSE")
PHOTO_MAX_SIDE = 1600
# Made by the build from the photo, for the list of the pieces.
THUMBNAIL_FILE = "thumbnail.jpg"
THUMBNAIL_MAX_SIDE = 240
MAIN_BRANCH = "main"

_GITHUB_URL = re.compile(
    r"(?:https://(?:[^/@]+@)?|ssh://git@|git@)github\.com[:/](?P<owner>[A-Za-z0-9-]+)/[^/]+/?"
)


@dataclass(frozen=True)
class Entry:
    """A printed project as the page shows it."""

    name: str
    title: str
    description: str


def owner_from_url(url: str) -> str:
    """Return the lowercase GitHub account that owns the repository at `url`."""
    match = _GITHUB_URL.fullmatch(url.strip())
    if not match:
        raise Agent3dError("il remote origin non è un repository GitHub: la vetrina usa Pages.")
    return match["owner"].lower()


def web_photo(original: bytes, max_side: int = PHOTO_MAX_SIDE) -> bytes:
    """Return an upright sRGB JPEG, resized for the web and without any metadata."""
    try:
        with Image.open(io.BytesIO(original)) as opened:
            profile = opened.info.get("icc_profile")
            image = ImageOps.exif_transpose(opened)
            image.thumbnail((max_side, max_side))
            if profile and image.mode == "RGB":
                source = ImageCms.ImageCmsProfile(io.BytesIO(profile))
                target = ImageCms.createProfile("sRGB")
                image = ImageCms.profileToProfile(image, source, target) or image
            # Only the pixels are copied: metadata live in the discarded image.
            clean = Image.new("RGB", image.size)
            clean.paste(image.convert("RGB"))
    except (OSError, ValueError, Image.DecompressionBombError, ImageCms.PyCMSError) as error:
        raise Agent3dError("fotografia illeggibile: usa un file JPEG, PNG o WebP.") from error
    output = io.BytesIO()
    clean.save(output, "JPEG", quality=82, optimize=True, progressive=True)
    return output.getvalue()


def format_entry(title: str, description: str) -> str:
    """Return the content of entry.toml."""
    if not title.strip() or not description.strip():
        raise Agent3dError("titolo e descrizione della vetrina non possono essere vuoti.")
    # A JSON string is also a valid TOML basic string.
    values = {"title": title.strip(), "description": description.strip()}
    return "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in values.items())


def parse_entry(name: str, content: str) -> Entry:
    try:
        data = tomllib.loads(content)
    except tomllib.TOMLDecodeError as error:
        raise Agent3dError(f"voce della vetrina {name!r} illeggibile: {error}.") from error
    title, description = data.get("title"), data.get("description")
    if not isinstance(title, str) or not isinstance(description, str):
        raise Agent3dError(f"voce della vetrina {name!r} senza titolo o descrizione.")
    return Entry(name, title, description)


def render_page(entries: list[Entry]) -> str:
    """Return the whole page; every text is escaped."""
    articles = []
    for entry in entries:
        paragraphs = "".join(
            f"<p>{html.escape(line.strip())}</p>"
            for line in entry.description.splitlines()
            if line.strip()
        )
        articles.append(
            _ARTICLE.format(
                name=html.escape(entry.name), title=html.escape(entry.title), text=paragraphs
            )
        )
    if len(entries) > 1:
        links = "\n".join(
            _LINK.format(name=html.escape(entry.name), title=html.escape(entry.title))
            for entry in entries
        )
        articles.insert(0, f'<nav aria-label="Pezzi in vetrina">\n{links}\n</nav>')
    content = "\n".join(articles) or "<p>Nessun progetto stampato, per ora.</p>"
    return _PAGE.replace("{{content}}", content)


def build_site(root: Path, owner: str, output: Path) -> list[Entry]:
    """Write the site of `owner` in `output`, a new or empty folder, and return its entries."""
    folder = root / SHOWCASE_DIR / owner.lower()
    entries = []
    try:
        output.mkdir(parents=True, exist_ok=True)
        if any(output.iterdir()):
            raise Agent3dError(f"{output} non è vuota: indica una cartella nuova.")
        for path in sorted(folder.glob(f"*/{ENTRY_FILE}")):
            entry = parse_entry(path.parent.name, path.read_text(encoding="utf-8"))
            missing = [name for name in VIEW_FILES if not (path.parent / name).is_file()]
            if missing:
                raise Agent3dError(
                    f"alla voce {entry.name!r} manca {', '.join(missing)}: "
                    "ripubblicala con agent-3d showcase-publish."
                )
            (output / entry.name).mkdir()
            for name in VIEW_FILES:
                (output / entry.name / name).write_bytes((path.parent / name).read_bytes())
            thumbnail = web_photo((path.parent / PHOTO_FILE).read_bytes(), THUMBNAIL_MAX_SIDE)
            (output / entry.name / THUMBNAIL_FILE).write_bytes(thumbnail)
            entries.append(entry)
        entries.sort(key=lambda entry: entry.title.casefold())
        assets = resources.files("agent_3d_designer") / "assets"
        for name in VIEWER_FILES:
            (output / name).write_bytes((assets / name).read_bytes())
        (output / "index.html").write_text(render_page(entries), encoding="utf-8")
    except OSError as error:
        raise Agent3dError(f"impossibile creare il sito: {error}.") from error
    return entries


def draw_views(project: Path) -> dict[str, bytes]:
    """Return the web render and the 3D model of a verified project, drawn from its source."""
    exports.require_verified(status.read_status(project))
    source = model.find_source(project)
    solidcraft.check_version()
    with tempfile.TemporaryDirectory(prefix="agent-3d-") as temporary:
        image, viewer_model = Path(temporary, "render.png"), Path(temporary, MODEL_FILE)
        solidcraft.render(source, image, RENDER_VIEW)
        solidcraft.export_viewer_model(source, viewer_model)
        try:
            return {
                RENDER_FILE: web_photo(image.read_bytes()),
                MODEL_FILE: viewer_model.read_bytes(),
            }
        except OSError as error:
            raise Agent3dError(f"SolidCraft non ha creato {error.filename}.") from error


def publish(root: Path, name: str, photo: Path | None, title: str, description: str) -> bool:
    """Commit and push the entry of a project on main; return False if nothing changed."""
    content = format_entry(title, description)
    owner = origin_owner(root)
    _require_synced_main(root)

    folder = root / SHOWCASE_DIR / owner / name
    if photo is None and not (folder / PHOTO_FILE).is_file():
        raise Agent3dError(f"{name} non è ancora nella vetrina: indica la fotografia con --photo.")
    try:
        files = {PHOTO_FILE: web_photo(photo.read_bytes())} if photo else {}
    except OSError as error:
        raise Agent3dError(f"impossibile leggere {photo}: {error.strerror}.") from error

    files |= draw_views(root / PROJECTS_DIR / name)

    relative = folder.relative_to(root).as_posix()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ENTRY_FILE).write_text(content, encoding="utf-8")
        for file, data in files.items():
            (folder / file).write_bytes(data)
        _git(root, "add", "--", relative)
        if not _git(root, "diff", "--cached", "--name-only"):
            return False
        _git(root, "commit", "-m", f"docs(showcase): aggiorna {name} nella vetrina", "--", relative)
    except BaseException as error:
        # The tree was clean, so this discards only what was written here.
        for undo in (("reset", "-q"), ("checkout", "-q"), ("clean", "-fdq")):
            subprocess.run(["git", *undo, "--", relative], cwd=root, capture_output=True)
        if isinstance(error, OSError):
            raise Agent3dError(f"impossibile scrivere la voce: {error.strerror}.") from error
        raise
    try:
        _git(root, "push", "origin", MAIN_BRANCH)
    except Agent3dError as error:
        raise Agent3dError(
            f"voce salvata in un commit locale ma non pubblicata. {error}"
        ) from error
    return True


def origin_owner(root: Path) -> str:
    # Not "remote get-url": it would apply the user's insteadOf rewrites.
    return owner_from_url(_git(root, "config", "--get", "remote.origin.url"))


def _require_synced_main(root: Path) -> None:
    branch = _git(root, "branch", "--show-current")
    if branch != MAIN_BRANCH:
        raise Agent3dError(f"la vetrina si aggiorna solo da main, non da {branch or 'HEAD'!r}.")
    if _git(root, "status", "--porcelain"):
        raise Agent3dError("ci sono modifiche non salvate in git: la vetrina richiede main pulito.")
    _git(root, "fetch", "origin", MAIN_BRANCH)
    if _git(root, "rev-list", "FETCH_HEAD..HEAD"):
        raise Agent3dError("main ha commit non pubblicati: pubblicali prima della vetrina.")
    _git(root, "merge", "--ff-only", "FETCH_HEAD")


def _git(root: Path, *args: str) -> str:
    try:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    except OSError as error:
        raise Agent3dError(f"git non è utilizzabile: {error.strerror}.") from error
    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip()
        raise Agent3dError(f"git {args[0]} non riuscito: {details}")
    return result.stdout.strip()


_LINK = """\
<a href="#{name}"><img src="{name}/thumbnail.jpg" alt=""><span>{title}</span></a>"""

_ARTICLE = """\
<article id="{name}">
<div class="carousel" role="group" aria-label="Viste: {title}">
<div class="track">
<a href="{name}/photo.jpg"><img src="{name}/photo.jpg" loading="lazy" alt="Foto: {title}"></a>
<model-viewer src="{name}/model.glb" alt="Modello 3D: {title}" camera-controls \
camera-orbit="35deg 65deg 125%" min-field-of-view="8deg" interaction-prompt="none" \
touch-action="pan-y" exposure="0.7">
<p class="hint">Trascina per ruotare, zoom con rotellina o due dita</p></model-viewer>
<a href="{name}/render.jpg"><img src="{name}/render.jpg" loading="lazy" \
alt="Render 3D: {title}"></a>
</div>
<div class="views" hidden>
<button type="button" data-step="-1" aria-label="Vista precedente">&lsaquo;</button>
<button type="button" data-view="0">Foto</button>
<button type="button" data-view="1">Modello 3D</button>
<button type="button" data-view="2">Render</button>
<button type="button" data-step="1" aria-label="Vista successiva">&rsaquo;</button>
</div>
</div>
<div><h2>{title}</h2>{text}</div>
</article>"""

_PAGE = """\
<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Progetti 3D disegnati con un agente AI e stampati.">
<title>Pezzi stampati</title>
<script type="module" src="model-viewer.min.js"></script>
<style>
:root { color-scheme: light dark; --paper: #eef0ee; --ink: #1d2422; --soft: #55605c;
  --line: #b9c1bd; --accent: #c9321f; --stage: #252c31; }
@media (prefers-color-scheme: dark) {
  :root { --paper: #171b1a; --ink: #e8ecea; --soft: #a3aeaa; --line: #3b4441; --accent: #ff7a63; }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--paper); color: var(--ink);
  font: 1.0625rem/1.6 system-ui, sans-serif; }
header, main, footer { max-width: 70rem; margin: 0 auto; padding: 0 1.25rem; }
header { padding-top: 2rem; padding-bottom: 1.5rem; }
h1 { margin: 0; font-size: clamp(2rem, 6vw, 3rem); line-height: 1;
  letter-spacing: -.035em; }
header p { max-width: 36rem; margin: .5rem 0 0; color: var(--soft); }
nav { display: flex; gap: .75rem; overflow-x: auto; padding: 0 0 1.25rem; }
nav a { flex: 0 1 17rem; min-width: 10.25rem; display: flex; align-items: center; gap: .625rem;
  padding: .375rem .75rem .375rem .375rem; border: 1px solid var(--line); color: var(--soft);
  font-size: .9375rem; line-height: 1.25; text-decoration: none; }
nav a:hover { color: var(--ink); }
nav a:focus-visible { outline-offset: -3px; }
nav [aria-current] { border-color: var(--accent); color: var(--ink);
  box-shadow: inset 0 0 0 1px var(--accent); }
nav img { flex: none; width: 3.5rem; height: 3.5rem; object-fit: cover; }
article[hidden] { display: none; }
article { display: grid; gap: 1.5rem; padding: 2rem 0; border-top: 1px solid var(--line); }
article > * { min-width: 0; }
.track { display: flex; overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: none;
  background: var(--stage); }
.track > * { flex: 0 0 100%; width: 100%; height: auto; aspect-ratio: 4 / 3;
  scroll-snap-align: start; scroll-snap-stop: always; }
.track img { display: block; width: 100%; height: 100%; object-fit: contain; }
model-viewer { background: var(--stage); cursor: grab; --progress-bar-height: 0; }
.track > :focus-visible { outline-offset: -3px; }
.views { display: flex; border-bottom: 1px solid var(--line); }
.views[hidden] { display: none; }
.views button { flex: 1 1 auto; min-height: 2.75rem; padding: 0 .5rem; border: 0;
  border-bottom: 3px solid transparent; background: none; color: var(--soft); font: inherit;
  cursor: pointer; }
.views [data-step] { flex: 0 0 2.75rem; font-size: 1.5rem; line-height: 1; }
.views button:hover { color: var(--ink); }
.views [aria-current] { border-color: var(--accent); color: var(--ink); }
.track .hint { position: absolute; inset: 0 0 auto; max-width: none; margin: 0; padding: .5rem;
  color: #c3ccd1; font-size: .875rem; line-height: 1.3; text-align: center; pointer-events: none; }
h2 { margin: 0 0 .75rem; font-size: 1.75rem; line-height: 1.2; letter-spacing: -.015em; }
article p { max-width: 38rem; margin: 0 0 1rem; }
a { color: var(--accent); }
a:focus-visible, button:focus-visible, model-viewer:focus-visible {
  outline: 3px solid var(--accent); outline-offset: 3px; }
footer { padding-top: .5rem; padding-bottom: 3rem;
  color: var(--soft); font-size: .9375rem; }
@media (min-width: 48rem) {
  article { grid-template-columns: 3fr 2fr; gap: 2.5rem; padding: 2.5rem 0; }
}
</style>
</head>
<body>
<header>
<h1>Pezzi stampati</h1>
<p>Oggetti descritti a parole, modellati da un agente AI e stampati in 3D.</p>
</header>
<main>
{{content}}
</main>
<footer>Fatto con
<a href="https://github.com/toto-castaldi/agent-3d-designer">agent-3d-designer</a>.</footer>
<script>
const restart = new Map();
for (const carousel of document.querySelectorAll(".carousel")) {
  const track = carousel.querySelector(".track");
  const buttons = [...carousel.querySelectorAll("[data-view]")];
  const current = () => Math.round(track.scrollLeft / track.clientWidth);
  const mark = () => {
    const view = current();
    buttons.forEach((button, index) => {
      if (index === view) button.setAttribute("aria-current", "true");
      else button.removeAttribute("aria-current");
    });
  };
  // At once: with an animation, a second click would start from a view in between.
  const show = (view) => {
    track.scrollTo({
      left: ((view + buttons.length) % buttons.length) * track.clientWidth,
      behavior: "instant",
    });
    mark();
  };
  buttons.forEach((button, index) => button.addEventListener("click", () => show(index)));
  for (const button of carousel.querySelectorAll("[data-step]")) {
    button.addEventListener("click", () => show(current() + Number(button.dataset.step)));
  }
  track.addEventListener("scroll", mark, { passive: true });
  carousel.querySelector(".views").hidden = false;
  restart.set(carousel.closest("article"), () => show(0));
}

const pieces = [...restart.keys()];
// Its link must not scroll the page: the list has to stay in sight.
for (const piece of pieces) piece.style.scrollMarginTop = "100vh";
const choose = () => {
  const wanted = pieces.find((piece) => piece.id === location.hash.slice(1));
  const chosen = wanted ?? pieces[Math.floor(Math.random() * pieces.length)];
  for (const piece of pieces) piece.hidden = piece !== chosen;
  for (const link of document.querySelectorAll("nav a")) {
    if (link.hash.slice(1) === chosen.id) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
  }
  restart.get(chosen)();
};
if (pieces.length) {
  addEventListener("hashchange", choose);
  choose();
}
</script>
</body>
</html>
"""
