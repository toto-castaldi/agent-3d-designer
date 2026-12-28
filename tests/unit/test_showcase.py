import io
import re

import pytest
from PIL import Image

from agent_3d_designer import showcase
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.showcase import Entry

ORIENTATION, GPS, MAKE = 0x0112, 0x8825, 0x010F


def phone_photo(size: tuple[int, int] = (400, 200)) -> bytes:
    """A photo with GPS, camera and comment, to be rotated by 90 degrees clockwise."""
    image = Image.new("RGB", size, "blue")
    image.paste("red", (0, 0, size[0] // 2, size[1]))
    exif = Image.Exif()
    exif[ORIENTATION] = 6
    exif[MAKE] = "PhoneMaker"
    exif.get_ifd(GPS).update({1: "N", 2: (45.0, 32.0, 43.0)})
    output = io.BytesIO()
    image.save(output, "JPEG", exif=exif, comment=b"private comment", quality=95)
    return output.getvalue()


def test_photo_loses_every_metadata() -> None:
    original = phone_photo()
    with Image.open(io.BytesIO(original)) as before:
        assert before.getexif().get_ifd(GPS)

    result = showcase.web_photo(original)

    with Image.open(io.BytesIO(result)) as after:
        assert not after.getexif()
        assert set(after.info) <= {
            "jfif",
            "jfif_version",
            "jfif_unit",
            "jfif_density",
            "progressive",
            "progression",
        }
    for secret in (b"Exif", b"PhoneMaker", b"private comment"):
        assert secret in original
        assert secret not in result


def test_photo_is_upright() -> None:
    with Image.open(io.BytesIO(showcase.web_photo(phone_photo()))) as image:
        assert image.size == (200, 400)
        top, bottom = image.getpixel((100, 50)), image.getpixel((100, 350))
    assert isinstance(top, tuple) and isinstance(bottom, tuple)
    assert top[0] > 200 and bottom[2] > 200


def test_photo_is_reduced_but_never_enlarged() -> None:
    with Image.open(io.BytesIO(showcase.web_photo(phone_photo((3200, 1600))))) as image:
        assert image.size == (800, 1600)


def test_unreadable_photo_is_refused() -> None:
    with pytest.raises(Agent3dError, match="illeggibile"):
        showcase.web_photo(b"not an image")


@pytest.mark.parametrize(
    "url",
    [
        "git@github.com:Some-Maker/copy.git",
        "https://github.com/Some-Maker/copy",
        "ssh://git@github.com/Some-Maker/copy.git",
    ],
)
def test_owner_comes_from_the_github_url(url: str) -> None:
    assert showcase.owner_from_url(url) == "some-maker"


@pytest.mark.parametrize("url", ["git@gitlab.com:maker/copy.git", "/srv/git/copy", ""])
def test_other_services_are_refused(url: str) -> None:
    with pytest.raises(Agent3dError, match="GitHub"):
        showcase.owner_from_url(url)


def entry(name: str = "pezzo", photos: int = 1, bodies: tuple[str, ...] = ("Uno",)) -> Entry:
    return Entry(name, f"Pezzo {name}", "Testo", photos, bodies)


def test_entry_survives_writing_and_reading() -> None:
    original = Entry("pezzo", 'Il "più" \\ bello', "Prima riga.\nSeconda: 20°.", 2, ("A", 'B"'))

    assert showcase.parse_entry("pezzo", showcase.format_entry(original)) == original


def test_empty_text_is_refused() -> None:
    with pytest.raises(Agent3dError, match="vuoti"):
        showcase.check_text("Titolo", "  ")


@pytest.mark.parametrize(
    "content",
    ["", "photos = 0\nbodies = ['A']", "photos = 1\nbodies = []", "photos = true\nbodies = ['A']"],
)
def test_entry_without_photos_or_bodies_says_how_to_fix_it(content: str) -> None:
    with pytest.raises(Agent3dError, match="showcase-publish"):
        showcase.parse_entry("pezzo", f"title = 'T'\ndescription = 'D'\n{content}")


def test_page_shows_entries_with_escaped_text() -> None:
    page = showcase.render_page(
        [Entry("pezzo", "A & B", "<script>x</script>\n\nDue", 1, ("<b>", "Due"))], "maker"
    )

    assert "<h2>A &amp; B</h2>" in page
    assert "<script>x" not in page and "<b>" not in page
    assert "<p>Due</p>" in page


def test_every_item_is_in_its_section() -> None:
    page = showcase.render_page([entry(photos=3, bodies=("Anima", "Guscio"))], "maker")

    sections = re.findall(r'<section aria-label="([^"]*)">(.*?)</section>', page, re.DOTALL)
    assert [name for name, _ in sections] == ["Foto", "Modello 3D", "Render"]
    items = [re.findall(r'(?<= )src="([^"]*)"', content) for _, content in sections]
    assert items == [
        ["pezzo/photo-1.jpg", "pezzo/photo-2.jpg", "pezzo/photo-3.jpg"],
        ["pezzo/model-1.glb", "pezzo/model-2.glb"],
        ["pezzo/render-1.jpg", "pezzo/render-2.jpg"],
    ]
    for _, content in sections[1:]:
        assert re.findall(r'data-label="([^"]*)"', content) == ["Anima", "Guscio"]


def test_arrows_are_only_inside_the_sections() -> None:
    page = showcase.render_page([entry()], "maker")

    outside = re.sub(r"<section.*?</section>", "", page, flags=re.DOTALL)
    assert page.count('data-step="1" aria-label') == 3
    assert 'data-step="1" aria-label' not in outside


def test_page_loads_nothing_from_other_sites() -> None:
    page = showcase.render_page([entry()], "maker")

    assert "camera-controls" in page
    assert not [url for url in re.findall(r'src="([^"]*)"', page) if "//" in url]


def test_catalog_links_every_entry_in_order() -> None:
    names = ["uno", "due", "tre"]

    page = showcase.render_page([entry(name) for name in names], "maker")

    (catalog,) = re.findall(r"<nav.*?</nav>", page, re.DOTALL)
    assert re.findall(r'<a href="#([^"]*)"', catalog) == names
    assert re.findall(r'src="([^"]*)" loading="lazy"', catalog) == [
        f"{name}/thumbnail.jpg" for name in names
    ]
    assert re.findall(r'<article id="([^"]*)"', page) == names


def test_every_entry_leads_to_the_catalog_and_to_its_neighbours() -> None:
    page = showcase.render_page([entry(name) for name in ("uno", "due", "tre")], "maker")

    pagers = re.findall(r'<div class="pager">(.*?)</div>', page, re.DOTALL)
    assert [re.findall(r'href="#([^"]*)"', pager) for pager in pagers] == [
        ["", "tre", "due"],
        ["", "uno", "tre"],
        ["", "due", "uno"],
    ]


def test_single_entry_has_no_catalog() -> None:
    page = showcase.render_page([entry()], "maker")

    assert "<nav" not in page
    assert '<div class="pager">' not in page


def test_thumbnail_is_small() -> None:
    data = showcase.web_photo(phone_photo((1600, 800)), showcase.THUMBNAIL_MAX_SIDE)

    with Image.open(io.BytesIO(data)) as image:
        assert image.size == (240, 480)


@pytest.mark.parametrize("names", [["uno"], ["uno", "due"]])
def test_original_showcase_shows_the_license_outside_catalog_and_pieces(names: list[str]) -> None:
    page = showcase.render_page([entry(name) for name in names], "Toto-Castaldi")

    # The footer follows the main content, so it is visible with the catalog and with any piece.
    footer = page.split("</main>")[1].split("</footer>")[0]
    assert "Toto Antonio Castaldi" in footer and "CC BY-NC 4.0" in footer
    assert "https://creativecommons.org/licenses/by-nc/4.0/" in footer
    assert "https://github.com/toto-castaldi/agent-3d-designer/issues/new" in footer
    assert "{{" not in page


def test_showcase_of_another_maker_has_no_license_of_the_original() -> None:
    page = showcase.render_page([entry()], "maker")

    for text in ("Toto Antonio Castaldi", "CC BY-NC", "creativecommons", "/issues", "{{"):
        assert text not in page
