"""Build the section posters and toolkit loop from the repository's source assets.

Requires Pillow, resvg-py and the Windows display fonts used by build_poster.py.
"""

from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw
from resvg_py import svg_to_bytes

from build_poster import ASSETS, SCALE, box, display, fitted_photo, font, label, line


FONTS = Path("C:/Windows/Fonts")
INK = "#10100f"
PAPER = "#f0ece1"
MUTED = "#b9b5aa"
RULE = "#6d685e"
SVG = "{http://www.w3.org/2000/svg}"
GROUPS = {
    "interfaces": ("React", "Next.js", "TypeScript", "Tailwind CSS", "Three.js"),
    "systems": ("Node.js", "Express", "Firebase", "Supabase", "PostgreSQL"),
    "mobile-design": ("Flutter", "Dart", "React Native", "Figma", "Photoshop"),
}


def stock(width, height, tint=INK):
    return Image.new("RGBA", (width * SCALE, height * SCALE), tint)


def typeface(filename, size):
    return font(FONTS, filename, size)


def about_poster():
    sheet = stock(540, 195)
    d = ImageDraw.Draw(sheet)
    mono = typeface("consola.ttf", 13)
    bold = typeface("impact.ttf", 104)
    box(d, (0, 0, 539, 194), RULE)
    label(d, "@HAKKAI-ASF", (16, 8), mono, MUTED)
    line(d, [(16, 30), (524, 30)], RULE)
    display(sheet, "ABOUT", (15, 42), 326, 91, bold, PAPER)
    display(sheet, "ME", (353, 42), 169, 91, bold, PAPER)
    line(d, [(16, 145), (524, 145)], RULE)
    label(d, "FULL-STACK DEVELOPER", (16, 153), mono, PAPER)
    label(d, "NATIONAL UNIVERSITY / MANILA", (16, 172), mono, MUTED)
    return sheet


def work_poster():
    sheet = stock(760, 280)
    d = ImageDraw.Draw(sheet)
    mono = typeface("consola.ttf", 12)
    box(d, (0, 0, 759, 279), RULE)
    display(sheet, "SELECTED WORK", (15, 16), 627, 66, typeface("impact.ttf", 100), PAPER)
    line(d, [(15, 94), (744, 94)], RULE)
    items = (
        ("klase", "KLASE", "3D CLASSROOM", (0.5, 0.5)),
        ("kingnjet", "KINGNJET RUGS", "COMMERCE STOREFRONT", (0.5, 0.5)),
        ("rightpick", "RIGHTPICK", "BROWSER EXTENSION", (0.2, 0.5)),
    )
    headline = typeface("impact.ttf", 31)
    for i, (stem, title, subtitle, position) in enumerate(items):
        x = 15 + i * 245
        thumb = fitted_photo(ASSETS / f"project-{stem}.png", (238, 117), position)
        sheet.paste(thumb, (x * SCALE, 107 * SCALE))
        display(sheet, title, (x, 234), round(headline.getlength(title) / SCALE), 22, headline, PAPER)
        label(d, subtitle, (x, 261), mono, MUTED)
    return sheet


def syncra_poster():
    sheet = stock(760, 201, PAPER)
    d = ImageDraw.Draw(sheet)
    mono = typeface("consola.ttf", 13)
    label(d, "STARTUP", (18, 11), mono, INK)
    line(d, [(18, 33), (548, 33)], "#767166")
    display(sheet, "SYNCRA", (15, 42), 524, 100, typeface("impact.ttf", 125), INK)
    line(d, [(18, 153), (548, 153)], "#767166")
    label(d, "CO-FOUNDER / FRONTEND DEVELOPER", (18, 166), typeface("consolab.ttf", 16), INK)
    line(d, [(565, 14), (565, 185)], "#767166")
    with Image.open(ASSETS / "syncra-glyph-ink.png") as source:
        mark = source.convert("RGBA").crop(source.getbbox())
    mark.thumbnail((110 * SCALE, 151 * SCALE), Image.Resampling.LANCZOS)
    sheet.alpha_composite(mark, (658 * SCALE - mark.width // 2, 99 * SCALE - mark.height // 2))
    return sheet


def tool_tiles():
    ET.register_namespace("", SVG[1:-1])
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    tiles = []
    for group, names in GROUPS.items():
        nodes = ET.parse(ASSETS / f"toolkit-{group}-clear.svg").getroot().findall(f"{SVG}g")
        for node, name in zip(nodes, names, strict=True):
            icon = next(node.iter(f"{SVG}svg"))
            icon.set("width", "67")
            icon.set("height", "67")
            icon.set("viewBox", "0 0 256 256")
            payload = svg_to_bytes(svg_string=ET.tostring(icon, encoding="unicode"))
            with Image.open(BytesIO(payload)) as source:
                glyph = source.convert("RGBA")
            tile = Image.new("RGBA", (120, 86))
            tile.alpha_composite(glyph, ((tile.width - glyph.width) // 2, -3))
            ImageDraw.Draw(tile).text(
                (60, 83), name, font=typeface("consolab.ttf", 8), fill=PAPER, anchor="mb"
            )
            tiles.append(tile)
    return tiles


def toolkit_loop():
    width, height = 760, 144
    base = Image.new("RGBA", (width, height), INK)
    d = ImageDraw.Draw(base)
    d.rectangle((0, 0, width - 1, height - 1), outline=RULE)
    d.text((14, 5), "TOOLKIT", font=typeface("impact.ttf", 17), fill=PAPER)
    d.text((744, 15), "INTERFACES / SYSTEMS / DESIGN", font=typeface("consola.ttf", 7), fill=MUTED, anchor="ra")
    d.line((14, 49, 745, 49), fill=RULE)
    tiles = tool_tiles()
    period = sum(tile.width for tile in tiles)
    track = Image.new("RGBA", (period * 2, 86))
    position = 0
    for tile in tiles * 2:
        track.alpha_composite(tile, (position, 0))
        position += tile.width

    def slide(offset):
        frame = base.copy()
        frame.alpha_composite(track.crop((offset, 0, offset + 730, 86)), (15, 54))
        return frame.convert("RGB")

    slide(0).save(ASSETS / "profile-toolkit-carousel-still.png", optimize=True)
    frames = [slide(offset).quantize(colors=128) for offset in range(0, period, 9)]
    frames[0].save(ASSETS / "profile-toolkit-carousel.gif", save_all=True, append_images=frames[1:],
                   duration=90, loop=0, disposal=1, optimize=True)


def main():
    for name, panel in (("about", about_poster()), ("work", work_poster()), ("syncra", syncra_poster())):
        panel.convert("RGB").save(ASSETS / f"profile-print-{name}.png", optimize=True)
    toolkit_loop()


if __name__ == "__main__":
    main()
