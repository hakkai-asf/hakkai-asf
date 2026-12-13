"""Render the profile lettering and graphics. Run with Python, Pillow, and Windows fonts."""

import argparse
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFont, ImageOps


ASSETS = Path(__file__).resolve().parents[1] / "assets"
SCALE = 2
SVG = "{http://www.w3.org/2000/svg}"
THEMES = {
    "dark": {"ink": "#f3f0e8", "sub": "#a4a9ae", "rule": "#646a70", "glyph": "white"},
    "light": {"ink": "#171719", "sub": "#454950", "rule": "#7b8188", "glyph": "ink"},
}
SECTIONS = (
    ("about", "ABOUT ME", ""),
    ("work", "SELECTED WORK", ""),
    ("toolkit", "TOOLKIT", ""),
    ("recognition", "RECOGNITION", ""),
    ("activity", "GITHUB ACTIVITY", "PUBLIC CONTRIBUTIONS"),
)


def canvas(width, height):
    return Image.new("RGBA", (width * SCALE, height * SCALE))


def font(directory, filename, size):
    return ImageFont.truetype(str(directory / filename), size * SCALE)


def label(draw, text, xy, face, color, anchor="la"):
    draw.text(tuple(value * SCALE for value in xy), text, font=face, fill=color, anchor=anchor)


def line(draw, xy, color, weight=1):
    draw.line([tuple(value * SCALE for value in pt) for pt in xy], fill=color, width=weight * SCALE)


def box(draw, corners, color, fill=None):
    draw.rectangle(tuple(value * SCALE for value in corners), outline=color, fill=fill, width=SCALE)


def display(image, words, xy, width, height, face, color):
    """Set a snug display line inside a known box, anchored at its top left."""
    mask = Image.new("L", (round(face.getlength(words)) + 24, face.size * 2))
    ImageDraw.Draw(mask).text((10, 0), words, font=face, fill=255)
    bounds = mask.getbbox()
    mask = mask.crop(bounds)
    mask = mask.resize((width * SCALE, height * SCALE), Image.Resampling.LANCZOS)
    ink = Image.new("RGBA", mask.size, color)
    ink.putalpha(mask)
    image.alpha_composite(ink, tuple(value * SCALE for value in xy))


def drawing(draw, palette):
    """Draw an original perspective grid from nested rectangles."""
    outer = (542, 81, 737, 222)
    center = (640, 151)
    fractions = (1, .78, .60, .45, .32, .20)
    for factor in fractions:
        bounds = tuple(round(center[index % 2] + (coord - center[index % 2]) * factor)
                       for index, coord in enumerate(outer))
        box(draw, bounds, palette["rule"])
    for fraction in (.0, .25, .5, .75, 1.0):
        x = outer[0] + (outer[2] - outer[0]) * fraction
        y = outer[1] + (outer[3] - outer[1]) * fraction
        for px, py in [(x, outer[1]), (x, outer[3]), (outer[0], y), (outer[2], y)]:
            near = tuple(round(origin + (point - origin) * .20) for origin, point in zip(center, (px, py)))
            line(draw, [(round(px), round(py)), near], palette["rule"])
    box(draw, (635, 146, 645, 156), palette["ink"], palette["ink"])


def fitted_photo(path, dimensions, position=(0.5, 0.5)):
    with Image.open(path) as photo:
        return ImageOps.fit(
            ImageOps.exif_transpose(photo).convert("RGB"),
            tuple(value * SCALE for value in dimensions),
            method=Image.Resampling.LANCZOS,
            centering=position,
        )


def feature_project(directory, palette):
    image = canvas(760, 226)
    draw = ImageDraw.Draw(image)
    mono = font(directory, "consola.ttf", 12)
    body = font(directory, "arial.ttf", 16)
    screenshot = fitted_photo(ASSETS / "project-klase.png", (435, 218))
    image.paste(screenshot, (14 * SCALE, 2 * SCALE))
    label(draw, "INTERACTIVE / EDUCATION", (470, 12), mono, palette["sub"])
    display(image, "KLASE", (470, 41), 240, 59, font(directory, "impact.ttf", 88), palette["ink"])
    for row, words in enumerate(("A shared 3D classroom with", "avatars, real-time movement,", "and proximity chat.")):
        label(draw, words, (471, 115 + row * 22), body, palette["ink"])
    line(draw, [(471, 188), (744, 188)], palette["rule"])
    label(draw, "THREE.JS / COLYSEUS / SUPABASE", (471, 200), mono, palette["sub"])
    return image


def project_card(directory, palette, slug, title, tag, stack):
    image = canvas(355, 245)
    draw = ImageDraw.Draw(image)
    mono = font(directory, "consola.ttf", 11)
    label(draw, tag, (0, 3), mono, palette["sub"])
    position = (0.15, 0.5) if slug == "rightpick" else (0.5, 0.5)
    screenshot = fitted_photo(ASSETS / f"project-{slug}.png", (355, 155), position)
    image.paste(screenshot, (0, 25 * SCALE))
    title_font = font(directory, "impact.ttf", 39)
    width = min(322, round(title_font.getlength(title) / SCALE))
    display(image, title, (0, 189), width, 31, title_font, palette["ink"])
    label(draw, stack, (0, 230), mono, palette["sub"])
    line(draw, [(335, 210), (353, 192), (342, 192)], palette["ink"])
    line(draw, [(353, 192), (353, 203)], palette["ink"])
    return image


def masthead(directory, palette):
    image = canvas(760, 353)
    draw = ImageDraw.Draw(image)
    condensed = font(directory, "impact.ttf", 180)
    mono = font(directory, "consola.ttf", 12)
    index = font(directory, "arialbd.ttf", 14)
    label(draw, "DEVELOPER PORTFOLIO", (14, 9), mono, palette["sub"])
    label(draw, "MANILA, PHILIPPINES", (745, 9), mono, palette["sub"], "ra")
    line(draw, [(14, 35), (745, 35)], palette["rule"])
    line(draw, [(519, 49), (519, 305)], palette["rule"])
    display(image, "HARRY", (14, 48), 480, 113, condensed, palette["ink"])
    display(image, "LAGTO", (14, 174), 480, 127, condensed, palette["ink"])
    label(draw, "FULL-STACK DEVELOPER", (542, 48), index, palette["ink"])
    drawing(draw, palette)
    label(draw, "NATIONAL UNIVERSITY", (542, 244), mono, palette["ink"])
    label(draw, "INFORMATION TECHNOLOGY", (542, 263), mono, palette["sub"])
    label(draw, "@HAKKAI-ASF", (542, 288), mono, palette["sub"])
    line(draw, [(14, 319), (745, 319)], palette["rule"])
    label(draw, "WEB  /  MOBILE  /  INTERACTIVE", (14, 330), mono, palette["sub"])
    return image


def section(directory, title, note, palette):
    image = canvas(760, 76)
    draw = ImageDraw.Draw(image)
    face = font(directory, "impact.ttf", 61)
    native_width = round(face.getlength(title) / SCALE)
    display(image, title, (13, 13), min(native_width, 545), 44, face, palette["ink"])
    if note:
        label(draw, note, (744, 32), font(directory, "consola.ttf", 12), palette["sub"], "ra")
    line(draw, [(13, 68), (744, 68)], palette["rule"])
    return image


def syncra(directory, palette):
    image = canvas(760, 152)
    draw = ImageDraw.Draw(image)
    mono = font(directory, "consola.ttf", 12)
    label(draw, "STARTUP", (13, 7), mono, palette["sub"])
    display(image, "SYNCRA", (13, 36), 352, 72, font(directory, "impact.ttf", 115), palette["ink"])
    label(draw, "CO-FOUNDER  /  FRONTEND DEVELOPER", (13, 122), mono, palette["sub"])
    line(draw, [(560, 11), (560, 136)], palette["rule"])
    with Image.open(ASSETS / f"syncra-glyph-{palette['glyph']}.png") as original:
        mark = original.crop(original.getbbox())
        mark.thumbnail((152, 236), Image.Resampling.LANCZOS)
        image.alpha_composite(mark, (1300 - mark.width // 2, 149 - mark.height // 2))
    return image


def toolkit(theme):
    ET.register_namespace("", SVG[1:-1])
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    tree = ET.parse(ASSETS / f"profile-toolkit-labels-bold-{theme}.svg")
    root = tree.getroot()
    definitions = ET.SubElement(root, f"{SVG}defs")
    filter_node = ET.SubElement(definitions, f"{SVG}filter", {"id": "poster-monochrome"})
    ET.SubElement(filter_node, f"{SVG}feColorMatrix", {"type": "saturate", "values": "0"})
    for icon in root.findall(f"{SVG}g"):
        icon.set("filter", "url(#poster-monochrome)")
    path = ASSETS / f"poster-toolkit-icons-{theme}.svg"
    tree.write(path, encoding="utf-8", xml_declaration=True)
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font-dir", type=Path, default=Path("C:/Windows/Fonts"))
    directory = parser.parse_args().font_dir
    for theme, palette in THEMES.items():
        masthead(directory, palette).save(ASSETS / f"poster-cover-{theme}.png", optimize=True)
        feature_project(directory, palette).save(ASSETS / f"poster-klase-{theme}.png", optimize=True)
        project_card(directory, palette, "kingnjet", "KINGNJET RUGS", "COMMERCE / CLIENT WORK",
                     "NEXT.JS / EXPRESS / FIREBASE").save(ASSETS / f"poster-kingnjet-{theme}.png", optimize=True)
        project_card(directory, palette, "rightpick", "RIGHTPICK", "OPEN SOURCE / BROWSER EXTENSION",
                     "JAVASCRIPT / EXTENSIONS / AI APIS").save(ASSETS / f"poster-rightpick-{theme}.png", optimize=True)
        for slug, title, note in SECTIONS:
            section(directory, title, note, palette).save(ASSETS / f"poster-{slug}-{theme}.png", optimize=True)
        syncra(directory, palette).save(ASSETS / f"poster-syncra-{theme}.png", optimize=True)
        toolkit(theme)


if __name__ == "__main__":
    main()
