"""Showcase of the printed projects: web photos, entries, static page and publication on main."""

import html
import io
import json
import re
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageCms, ImageOps

from agent_3d_designer.errors import Agent3dError

SHOWCASE_DIR = "showcase"
ENTRY_FILE = "entry.toml"
PHOTO_FILE = "photo.jpg"
PHOTO_MAX_SIDE = 1600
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


def web_photo(original: bytes) -> bytes:
    """Return an upright sRGB JPEG, resized for the web and without any metadata."""
    try:
        with Image.open(io.BytesIO(original)) as opened:
            profile = opened.info.get("icc_profile")
            image = ImageOps.exif_transpose(opened)
            image.thumbnail((PHOTO_MAX_SIDE, PHOTO_MAX_SIDE))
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
        name, title = html.escape(entry.name), html.escape(entry.title)
        articles.append(
            f'<article id="{name}">'
            f'<a href="{name}.jpg"><img src="{name}.jpg" alt="Foto: {title}"></a>'
            f"<div><h2>{title}</h2>{paragraphs}</div></article>"
        )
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
            (output / f"{entry.name}.jpg").write_bytes((path.parent / PHOTO_FILE).read_bytes())
            entries.append(entry)
        entries.sort(key=lambda entry: entry.title.casefold())
        (output / "index.html").write_text(render_page(entries), encoding="utf-8")
    except OSError as error:
        raise Agent3dError(f"impossibile creare il sito: {error}.") from error
    return entries


def publish(root: Path, name: str, photo: Path | None, title: str, description: str) -> bool:
    """Commit and push the entry of a project on main; return False if nothing changed."""
    content = format_entry(title, description)
    owner = origin_owner(root)
    _require_synced_main(root)

    folder = root / SHOWCASE_DIR / owner / name
    if photo is None and not (folder / PHOTO_FILE).is_file():
        raise Agent3dError(f"{name} non è ancora nella vetrina: indica la fotografia con --photo.")
    try:
        image = web_photo(photo.read_bytes()) if photo else None
    except OSError as error:
        raise Agent3dError(f"impossibile leggere {photo}: {error.strerror}.") from error

    relative = folder.relative_to(root).as_posix()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ENTRY_FILE).write_text(content, encoding="utf-8")
        if image is not None:
            (folder / PHOTO_FILE).write_bytes(image)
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


_PAGE = """\
<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Progetti 3D disegnati con un agente AI e stampati.">
<title>Pezzi stampati</title>
<style>
:root { color-scheme: light dark; --paper: #eef0ee; --ink: #1d2422; --soft: #55605c;
  --line: #b9c1bd; --accent: #c9321f; }
@media (prefers-color-scheme: dark) {
  :root { --paper: #171b1a; --ink: #e8ecea; --soft: #a3aeaa; --line: #3b4441; --accent: #ff7a63; }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--paper); color: var(--ink);
  font: 1.0625rem/1.6 system-ui, sans-serif; }
header, main, footer { max-width: 70rem; margin: 0 auto; padding: 0 1.25rem; }
header { padding-top: 3.5rem; padding-bottom: 2.5rem; }
h1 { margin: 0; font-size: clamp(2.5rem, 8vw, 4.75rem); line-height: 1;
  letter-spacing: -.035em; }
header p { max-width: 36rem; margin: 1rem 0 0; color: var(--soft); }
article { display: grid; gap: 1.5rem; padding: 2rem 0; border-top: 1px solid var(--line); }
article:last-child { border-bottom: 1px solid var(--line); }
article img { display: block; width: 100%; max-height: 42rem; object-fit: cover; }
h2 { margin: 0 0 .75rem; font-size: 1.75rem; line-height: 1.2; letter-spacing: -.015em; }
article p { max-width: 38rem; margin: 0 0 1rem; }
a { color: var(--accent); }
a:focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; }
footer { padding-top: 1.5rem; padding-bottom: 3rem;
  color: var(--soft); font-size: .9375rem; }
@media (min-width: 48rem) {
  article { grid-template-columns: 3fr 2fr; gap: 3rem; padding: 3rem 0; }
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
</body>
</html>
"""
