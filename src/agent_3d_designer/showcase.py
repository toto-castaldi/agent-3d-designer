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
# The only photo of an entry written before entries could have several.
LEGACY_PHOTO_FILE = "photo.jpg"
RENDER_VIEW = "iso"
# Served by the site itself, so that visitors contact no other service.
VIEWER_FILES = ("model-viewer.min.js", "model-viewer.LICENSE")
PHOTO_MAX_SIDE = 1600
# Made by the build from the photo, for the list of the pieces.
THUMBNAIL_FILE = "thumbnail.jpg"
THUMBNAIL_MAX_SIDE = 480
MAIN_BRANCH = "main"
# The license note is only for the pieces of this account: other makers choose their own terms.
ORIGINAL_OWNER = "toto-castaldi"

_GITHUB_URL = re.compile(
    r"(?:https://(?:[^/@]+@)?|ssh://git@|git@)github\.com[:/](?P<owner>[A-Za-z0-9-]+)/[^/]+/?"
)


@dataclass(frozen=True)
class Entry:
    """A printed project as the page shows it."""

    name: str
    title: str
    description: str
    photos: int
    bodies: tuple[str, ...]

    @property
    def files(self) -> list[str]:
        """The files that the page needs, in the order in which it shows them."""
        numbers = range(1, len(self.bodies) + 1)
        return [
            *(photo_file(number) for number in range(1, self.photos + 1)),
            *(model_file(number) for number in numbers),
            *(render_file(number) for number in numbers),
        ]


def photo_file(number: int) -> str:
    return f"photo-{number}.jpg"


def model_file(number: int) -> str:
    return f"model-{number}.glb"


def render_file(number: int) -> str:
    return f"render-{number}.jpg"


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


def check_text(title: str, description: str) -> None:
    if not title.strip() or not description.strip():
        raise Agent3dError("titolo e descrizione della vetrina non possono essere vuoti.")


def format_entry(entry: Entry) -> str:
    """Return the content of entry.toml."""
    values = {
        "title": entry.title,
        "description": entry.description,
        "photos": entry.photos,
        "bodies": list(entry.bodies),
    }
    # A JSON string, number or list of strings is also valid TOML.
    return "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in values.items())


def parse_entry(name: str, content: str) -> Entry:
    try:
        data = tomllib.loads(content)
    except tomllib.TOMLDecodeError as error:
        raise Agent3dError(f"voce della vetrina {name!r} illeggibile: {error}.") from error
    title, description = data.get("title"), data.get("description")
    if not isinstance(title, str) or not isinstance(description, str):
        raise Agent3dError(f"voce della vetrina {name!r} senza titolo o descrizione.")
    photos, bodies = data.get("photos"), data.get("bodies")
    if (
        type(photos) is not int
        or photos < 1
        or not isinstance(bodies, list)
        or not bodies
        or not all(isinstance(body, str) for body in bodies)
    ):
        raise Agent3dError(
            f"la voce {name!r} non indica foto e corpi: ripubblicala con agent-3d showcase-publish."
        )
    return Entry(name, title, description, photos, tuple(bodies))


def render_page(entries: list[Entry], owner: str) -> str:
    """Return the whole page of `owner`; every text is escaped."""
    articles = []
    for index, entry in enumerate(entries):
        paragraphs = "".join(
            f"<p>{html.escape(line.strip())}</p>"
            for line in entry.description.splitlines()
            if line.strip()
        )
        name, title = html.escape(entry.name), html.escape(entry.title)
        photos = [
            _IMAGE.format(file=f"{name}/{photo_file(number)}", label="", alt=f"Foto: {title}")
            for number in range(1, entry.photos + 1)
        ]
        models, renders = [], []
        for number, body in enumerate(entry.bodies, 1):
            # The name of the only body says nothing to a visitor.
            label = html.escape(body) if len(entry.bodies) > 1 else ""
            what = f"{title}, {label}" if label else title
            models.append(
                _MODEL.format(
                    file=f"{name}/{model_file(number)}", label=label, alt=f"Modello 3D: {what}"
                )
            )
            renders.append(
                _IMAGE.format(
                    file=f"{name}/{render_file(number)}", label=label, alt=f"Render 3D: {what}"
                )
            )
        sections = "\n".join(
            _SECTION.format(section=section, items="\n".join(items))
            for section, items in (("Foto", photos), ("Modello 3D", models), ("Render", renders))
        )
        pager = ""
        if len(entries) > 1:
            previous, following = entries[index - 1], entries[(index + 1) % len(entries)]
            pager = _PAGER.format(
                previous=html.escape(previous.name),
                previous_title=html.escape(previous.title),
                following=html.escape(following.name),
                following_title=html.escape(following.title),
            )
        articles.append(
            _ARTICLE.format(name=name, title=title, text=paragraphs, sections=sections, pager=pager)
        )
    if len(entries) > 1:
        links = "\n".join(
            _LINK.format(name=html.escape(entry.name), title=html.escape(entry.title))
            for entry in entries
        )
        articles.insert(0, f'<nav aria-label="Tutti i pezzi">\n{links}\n</nav>')
    content = "\n".join(articles) or "<p>Nessun progetto stampato, per ora.</p>"
    license_note = _LICENSE_NOTE if owner.lower() == ORIGINAL_OWNER else ""
    return _PAGE.replace("{{license}}", license_note).replace("{{content}}", content)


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
            missing = [name for name in entry.files if not (path.parent / name).is_file()]
            if missing:
                raise Agent3dError(
                    f"alla voce {entry.name!r} manca {', '.join(missing)}: "
                    "ripubblicala con agent-3d showcase-publish."
                )
            (output / entry.name).mkdir()
            for name in entry.files:
                (output / entry.name / name).write_bytes((path.parent / name).read_bytes())
            thumbnail = web_photo((path.parent / photo_file(1)).read_bytes(), THUMBNAIL_MAX_SIDE)
            (output / entry.name / THUMBNAIL_FILE).write_bytes(thumbnail)
            entries.append(entry)
        entries.sort(key=lambda entry: entry.title.casefold())
        assets = resources.files("agent_3d_designer") / "assets"
        for name in VIEWER_FILES:
            (output / name).write_bytes((assets / name).read_bytes())
        (output / "index.html").write_text(render_page(entries, owner), encoding="utf-8")
    except OSError as error:
        raise Agent3dError(f"impossibile creare il sito: {error}.") from error
    return entries


def draw_bodies(project: Path) -> tuple[tuple[str, ...], dict[str, bytes]]:
    """Return the bodies of a verified project and, for each, its 3D model and web render."""
    exports.require_verified(status.read_status(project))
    source = model.find_source(project)
    solidcraft.check_version()
    names = tuple(body.name for body in solidcraft.Geometry(source).bodies)
    if not names:
        raise Agent3dError(f"{source} non contiene corpi.")
    files = {}
    with tempfile.TemporaryDirectory(prefix="agent-3d-") as temporary:
        viewer_model, alone, image = (
            Path(temporary, name) for name in ("body.glb", "body.step", "body.png")
        )
        try:
            for number, name in enumerate(names, 1):
                solidcraft.export_body(source, name, viewer_model, None)
                # A snapshot draws every body of its input: this one has a single body.
                solidcraft.export_body(source, name, alone, None)
                solidcraft.render(alone, image, RENDER_VIEW)
                files[model_file(number)] = viewer_model.read_bytes()
                files[render_file(number)] = web_photo(image.read_bytes())
        except OSError as error:
            raise Agent3dError(f"SolidCraft non ha creato {error.filename}.") from error
    return names, files


def publish(root: Path, name: str, photos: list[Path], title: str, description: str) -> bool:
    """Commit and push the entry of a project on main; return False if nothing changed.

    Without photos the entry keeps those that it has.
    """
    check_text(title, description)
    owner = origin_owner(root)
    _require_synced_main(root)

    folder = root / SHOWCASE_DIR / owner / name
    try:
        if photos:
            images = [web_photo(photo.read_bytes()) for photo in photos]
        else:
            images = [photo.read_bytes() for photo in _current_photos(folder)]
    except OSError as error:
        raise Agent3dError(f"impossibile leggere {error.filename}: {error.strerror}.") from error
    if not images:
        raise Agent3dError(f"{name} non è ancora nella vetrina: indica le fotografie con --photo.")

    bodies, files = draw_bodies(root / PROJECTS_DIR / name)
    files |= {photo_file(number): image for number, image in enumerate(images, 1)}
    entry = Entry(name, title.strip(), description.strip(), len(images), bodies)
    files[ENTRY_FILE] = format_entry(entry).encode()

    relative = folder.relative_to(root).as_posix()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.iterdir():
            if old.name not in files:
                old.unlink()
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


def _current_photos(folder: Path) -> list[Path]:
    """Return the photos of a published entry, in order."""
    photos: list[Path] = []
    while (photo := folder / photo_file(len(photos) + 1)).is_file():
        photos.append(photo)
    legacy = folder / LEGACY_PHOTO_FILE
    return photos or ([legacy] if legacy.is_file() else [])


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
<a href="#{name}"><img src="{name}/thumbnail.jpg" loading="lazy" alt=""><span>{title}</span></a>"""

_IMAGE = """\
<a href="{file}" data-label="{label}"><img src="{file}" loading="lazy" alt="{alt}"></a>"""

_MODEL = """\
<model-viewer src="{file}" data-label="{label}" alt="{alt}" camera-controls \
camera-orbit="35deg 65deg 125%" min-field-of-view="8deg" interaction-prompt="none" \
touch-action="pan-y" exposure="0.7">
<p class="hint">Trascina per ruotare, zoom con rotellina o due dita</p></model-viewer>"""

_SECTION = """\
<section aria-label="{section}">
<div class="stage">
<div class="track">
{items}
</div>
<button type="button" data-step="-1" aria-label="Precedente" hidden>&lsaquo;</button>
<button type="button" data-step="1" aria-label="Successivo" hidden>&rsaquo;</button>
</div>
<p class="caption" aria-live="polite" hidden></p>
</section>"""

_PAGER = """
<div class="pager">
<a href="#">Tutti i pezzi</a>
<a href="#{previous}" aria-label="Precedente: {previous_title}">&lsaquo; Precedente</a>
<a href="#{following}" aria-label="Successivo: {following_title}">Successivo &rsaquo;</a>
</div>"""

_ARTICLE = """\
<article id="{name}" aria-label="{title}" tabindex="-1">{pager}
<div class="gallery" role="group" aria-label="Viste: {title}">
{sections}
<div class="views" hidden>
<button type="button">Foto</button>
<button type="button">Modello 3D</button>
<button type="button">Render</button>
</div>
</div>
<div><h2>{title}</h2>{text}</div>
</article>"""

_LICENSE_NOTE = """
<p>Foto, render e modelli 3D di Toto Antonio Castaldi, a uso libero non commerciale con licenza
<a href="https://creativecommons.org/licenses/by-nc/4.0/deed.it" rel="license">CC BY-NC 4.0</a>.
Vuoi guadagnarci, per esempio vendendo i pezzi?
<a href="https://github.com/toto-castaldi/agent-3d-designer/issues/new">Chiedi un accordo</a>.
</p>"""

_PAGE = """\
<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Progetti 3D disegnati con un agente AI e stampati.">
<title>Pezzi stampati</title>
<script>document.documentElement.className = "js";</script>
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
nav { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.25rem .75rem;
  padding: 0 0 2.5rem; }
nav a { color: var(--ink); font-size: .9375rem; line-height: 1.3; text-decoration: none;
  overflow-wrap: anywhere; }
nav a:hover { color: var(--accent); }
nav img { display: block; width: 100%; aspect-ratio: 1; margin-bottom: .5rem; object-fit: cover;
  background: var(--stage); }
nav[hidden], .js article:not([data-open]) { display: none; }
.pager { display: flex; flex-wrap: wrap; gap: 0 1.25rem; grid-column: 1 / -1; font-size: .9375rem; }
.pager a { display: flex; align-items: center; min-height: 2.75rem; }
.pager a:first-child { margin-right: auto; }
article { display: grid; gap: 1.5rem; padding: 1rem 0 2rem; border-top: 1px solid var(--line); }
article > * { min-width: 0; }
section[hidden], .stage button[hidden], .caption[hidden] { display: none; }
.stage { position: relative; }
.stage button { position: absolute; top: calc(50% - 1.5rem); width: 3rem; height: 3rem; padding: 0;
  border: 0; background: rgb(20 25 29 / .72); color: #fff; font: 1.75rem/1 system-ui, sans-serif;
  cursor: pointer; }
.stage button:hover { background: #14191d; }
.stage [data-step="-1"] { left: 0; }
.stage [data-step="1"] { right: 0; }
.gallery .caption { max-width: none; margin: 0; padding: .5rem 0; color: var(--soft);
  font-size: .9375rem; text-align: center; }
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
.views button:hover { color: var(--ink); }
.views [aria-current] { border-color: var(--accent); color: var(--ink); }
.track .hint { position: absolute; inset: 0 0 auto; max-width: none; margin: 0; padding: .5rem;
  color: #c3ccd1; font-size: .875rem; line-height: 1.3; text-align: center; pointer-events: none; }
h2 { margin: 0 0 .75rem; font-size: 1.75rem; line-height: 1.2; letter-spacing: -.015em; }
article p { max-width: 38rem; margin: 0 0 1rem; }
a { color: var(--accent); }
a:focus-visible, button:focus-visible, model-viewer:focus-visible, article:focus-visible {
  outline: 3px solid var(--accent); outline-offset: 3px; }
footer { padding-top: .5rem; padding-bottom: 3rem;
  color: var(--soft); font-size: .9375rem; }
footer p { max-width: 38rem; margin: 0 0 .75rem; }
@media (min-width: 40rem) {
  nav { grid-template-columns: repeat(auto-fill, minmax(11rem, 1fr)); gap: 1.75rem 1.25rem; }
}
@media (min-width: 48rem) {
  article { grid-template-columns: 3fr 2fr; gap: 1.5rem 2.5rem; padding: 1rem 0 2.5rem; }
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
<footer>{{license}}
<p>Fatto con
<a href="https://github.com/toto-castaldi/agent-3d-designer">agent-3d-designer</a>.</p>
</footer>
<script>
const restart = new Map();
// Shows one item at a time and returns how to go back to the first one.
const scroller = (section) => {
  const track = section.querySelector(".track");
  const items = [...track.children];
  const caption = section.querySelector(".caption");
  if (items.length < 2) return () => {};
  const current = () => Math.round(track.scrollLeft / track.clientWidth) || 0;
  const mark = () => {
    // A hidden section has no width.
    if (!track.clientWidth) return;
    const label = items[current()].dataset.label;
    const text = `${label ? `${label}, ` : ""}${current() + 1} di ${items.length}`;
    if (caption.textContent !== text) caption.textContent = text;
  };
  // At once: with an animation, a second click would start from an item in between.
  const show = (item) => {
    track.scrollTo({
      left: ((item + items.length) % items.length) * track.clientWidth,
      behavior: "instant",
    });
    mark();
  };
  for (const button of section.querySelectorAll("[data-step]")) {
    button.addEventListener("click", () => show(current() + Number(button.dataset.step)));
    button.hidden = false;
  }
  caption.hidden = false;
  track.addEventListener("scroll", mark, { passive: true });
  return () => show(0);
};
for (const gallery of document.querySelectorAll(".gallery")) {
  const sections = [...gallery.querySelectorAll("section")];
  const buttons = [...gallery.querySelectorAll(".views button")];
  const first = sections.map(scroller);
  const open = (view) => {
    sections.forEach((section, index) => { section.hidden = index !== view; });
    buttons.forEach((button, index) => {
      if (index === view) button.setAttribute("aria-current", "true");
      else button.removeAttribute("aria-current");
    });
    first[view]();
  };
  buttons.forEach((button, index) => button.addEventListener("click", () => open(index)));
  gallery.querySelector(".views").hidden = false;
  restart.set(gallery.closest("article"), () => open(0));
}

const pieces = [...restart.keys()];
// The browser must not scroll to an article: it is always shown from the top of the page.
for (const piece of pieces) piece.style.scrollMarginTop = "100vh";
const catalog = document.querySelector("nav");
// Where the visitor left the catalog. Stored, because opening a photo leaves the page.
const POSITION = "catalog-position";
const savePosition = () => {
  if (!catalog || catalog.hidden) return;
  try { sessionStorage.setItem(POSITION, scrollY); } catch { /* Storage can be disabled. */ }
};
const savedPosition = () => {
  try { return Number(sessionStorage.getItem(POSITION)); } catch { return 0; }
};
let opened;
const choose = () => {
  const previous = opened;
  opened = pieces.find((piece) => piece.id === location.hash.slice(1));
  if (!catalog) opened = pieces[0];
  for (const piece of pieces) piece.toggleAttribute("data-open", piece === opened);
  if (catalog) catalog.hidden = Boolean(opened);
  if (opened) restart.get(opened)();
  scrollTo(0, opened ? 0 : savedPosition());
  return previous;
};
if (pieces.length) {
  history.scrollRestoration = "manual";
  addEventListener("pagehide", savePosition);
  addEventListener("hashchange", () => {
    savePosition();
    const previous = choose();
    // The link just used is now hidden: keep the keyboard where the visitor is.
    const target = opened ?? catalog?.querySelector(`a[href="#${CSS.escape(previous?.id ?? "")}"]`);
    target?.focus({ preventScroll: true });
  });
  choose();
}
</script>
</body>
</html>
"""
