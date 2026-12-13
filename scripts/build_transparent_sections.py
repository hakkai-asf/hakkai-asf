"""Render transparent poster layers and toolkit GIFs from the profile assets."""

from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops, ImageDraw, ImageOps
from resvg_py import svg_to_bytes

from build_poster import ASSETS, SCALE, box, canvas, display, fitted_photo, font, label, line


FONTS = Path("C:/Windows/Fonts")
SVG = "{http://www.w3.org/2000/svg}"
THEMES = {
    "dark": ("#f3f0e8", "#aaa9a6", "#696866", "white"),
    "light": ("#151515", "#494847", "#777674", "ink"),
}
TOOLS = (
    ("interfaces", "INTERFACES", ("React", "Next.js", "TypeScript", "Tailwind CSS", "Three.js"), 1),
    ("systems", "SYSTEMS & DATA", ("Node.js", "Express", "Firebase", "Supabase", "PostgreSQL"), -1),
    ("mobile-design", "MOBILE & DESIGN", ("Flutter", "Dart", "React Native", "Figma", "Photoshop"), 1),
)


def face(filename, size):
    return font(FONTS, filename, size)


def ink_layer(source, color, black_point=26):
    """Treat the original light ink as a print separation on transparent stock."""
    original = source.convert("RGBA")
    contrast = ImageOps.grayscale(original).point(
        [max(0, min(255, round((value - black_point) * 255 / (235 - black_point))))
         for value in range(256)]
    )
    art = Image.new("RGBA", original.size, color)
    art.putalpha(ImageChops.multiply(contrast, original.getchannel("A")))
    return art


def register(draw, x, y, color):
    line(draw, [(x - 5, y), (x + 5, y)], color)
    line(draw, [(x, y - 5), (x, y + 5)], color)


def about(palette):
    ink, muted, rule, _ = palette
    art = canvas(560, 262)
    draw = ImageDraw.Draw(art)
    label(draw, "HARRY LAGTO / MANILA", (10, 5), face("consola.ttf", 13), muted)
    line(draw, [(10, 33), (548, 33)], rule)
    with Image.open(ASSETS / "about-ink-source.png") as source:
        illustration = ink_layer(source, ink, 44)
    illustration.thumbnail((333 * SCALE, 207 * SCALE), Image.Resampling.LANCZOS)
    art.alpha_composite(illustration, (217 * SCALE, 39 * SCALE))
    display(art, "ABOUT", (9, 48), 210, 69, face("impact.ttf", 104), ink)
    display(art, "ME", (9, 123), 123, 76, face("impact.ttf", 104), ink)
    label(draw, "FULL-STACK DEVELOPER", (11, 214), face("consola.ttf", 13), ink)
    label(draw, "NATIONAL UNIVERSITY", (11, 235), face("consola.ttf", 13), muted)
    line(draw, [(10, 255), (548, 255)], rule)
    return art


def work(palette):
    ink, muted, rule, _ = palette
    art = canvas(760, 281)
    draw = ImageDraw.Draw(art)
    display(art, "SELECTED WORK", (15, 14), 637, 66, face("impact.ttf", 100), ink)
    register(draw, 729, 46, rule)
    line(draw, [(15, 94), (744, 94)], rule)
    items = (
        ("klase", "KLASE", "3D CLASSROOM", (0.5, 0.5)),
        ("kingnjet", "KINGNJET RUGS", "COMMERCE STOREFRONT", (0.5, 0.5)),
        ("rightpick", "RIGHTPICK", "BROWSER EXTENSION", (0.2, 0.5)),
    )
    title_font = face("impact.ttf", 31)
    for index, (slug, name, category, focus) in enumerate(items):
        x = 15 + index * 245
        preview = fitted_photo(ASSETS / f"project-{slug}.png", (238, 117), focus)
        art.paste(preview, (x * SCALE, 107 * SCALE))
        display(art, name, (x, 234), round(title_font.getlength(name) / SCALE), 22, title_font, ink)
        label(draw, category, (x, 261), face("consola.ttf", 12), muted)
    return art


def syncra(palette):
    ink, muted, rule, variant = palette
    art = canvas(760, 189)
    draw = ImageDraw.Draw(art)
    label(draw, "STARTUP", (16, 8), face("consola.ttf", 13), muted)
    line(draw, [(16, 31), (548, 31)], rule)
    display(art, "SYNCRA", (14, 41), 510, 94, face("impact.ttf", 125), ink)
    line(draw, [(16, 147), (548, 147)], rule)
    label(draw, "CO-FOUNDER / FRONTEND DEVELOPER", (16, 158), face("consolab.ttf", 15), ink)
    line(draw, [(562, 12), (562, 175)], rule)
    for x, y in ((591, 18), (726, 18), (591, 166), (726, 166)):
        register(draw, x, y, rule)
    with Image.open(ASSETS / f"syncra-glyph-{variant}.png") as source:
        mark = source.crop(source.getbbox())
    mark.thumbnail((98 * SCALE, 133 * SCALE), Image.Resampling.LANCZOS)
    art.alpha_composite(mark, (659 * SCALE - mark.width // 2, 94 * SCALE - mark.height // 2))
    return art


def editorial_heading(title, subtitle, width, motif, palette):
    ink, muted, rule, _ = palette
    art = canvas(760, 123)
    d = ImageDraw.Draw(art)
    display(art, title, (14, 11), width, 67, face("impact.ttf", 100), ink)
    line(d, [(14, 90), (745, 90)], rule)
    label(d, subtitle, (15, 103), face("consola.ttf", 12), muted)
    if motif == "bars":
        for idx, height in enumerate((12, 24, 18, 35, 27, 45, 36, 54)):
            x = 617 + idx * 15
            box(d, (x, 76 - height, x + 8, 76), rule, ink if idx % 3 == 0 else None)
    elif motif == "award":
        for inset in (0, 8):
            d.polygon([(SCALE * x, SCALE * y) for x, y in (
                (681, 11 + inset), (726 - inset, 44), (681, 77 - inset), (636 + inset, 44)
            )], outline=rule, width=SCALE)
        register(d, 681, 44, ink)
    else:
        for x in range(633, 747, 16):
            for y in (28, 44, 60):
                box(d, (x, y, x + 7, y + 7), rule, ink if (x + y) % 3 == 0 else None)
    return art


def mono_icon(node, theme):
    icon = next(node.iter(f"{SVG}svg"))
    icon.set("width", "39")
    icon.set("height", "39")
    icon.set("viewBox", "0 0 256 256")
    data = svg_to_bytes(svg_string=ET.tostring(icon, encoding="unicode"))
    with Image.open(BytesIO(data)) as source:
        rgba = source.convert("RGBA")
    lum = ImageOps.grayscale(rgba)
    low, high = (151, 255) if theme == "dark" else (28, 116)
    lut = [round(low + (high - low) * i / 255) for i in range(256)]
    if theme == "light":
        lut.reverse()
    return Image.merge("RGBA", (*(lum.point(lut) for _ in range(3)), rgba.getchannel("A")))


def gif_frame(rgba):
    """Reserve palette index zero for transparency and use 255 neutral shades."""
    lum = ImageOps.grayscale(rgba)
    neutral = lum.point([max(1, value) for value in range(256)])
    indexed = Image.new("P", rgba.size)
    indexed.putpalette([component for i in range(256) for component in (i, i, i)])
    indexed.paste(neutral, mask=rgba.getchannel("A").point([0] * 110 + [255] * 146))
    return indexed


def toolkit_rows(theme, palette):
    ink, muted, rule, _ = palette
    for slug, title, names, direction in TOOLS:
        width, height, left, step = 760, 73, 153, 120
        period = step * len(names)
        base = Image.new("RGBA", (width, height))
        d = ImageDraw.Draw(base)
        d.text((10, 36), title, fill=ink, font=face("consolab.ttf", 7), anchor="lm")
        d.line((left - 10, 8, left - 10, 64), fill=rule)
        track = Image.new("RGBA", (period * 3, height))
        nodes = ET.parse(ASSETS / f"toolkit-{slug}-clear.svg").getroot().findall(f"{SVG}g")
        tiles = list(zip((mono_icon(node, theme) for node in nodes), names, strict=True))
        for position, (glyph, name) in enumerate(tiles * 3):
            center = step * position + step // 2
            track.alpha_composite(glyph, (center - glyph.width // 2, 7))
            ImageDraw.Draw(track).text((center, 67), name, font=face("consolab.ttf", 7), fill=ink, anchor="mb")

        def render(offset):
            frame = base.copy()
            frame.alpha_composite(track.crop((offset, 0, offset + width - left, height)), (left, 0))
            return frame

        prefix = ASSETS / f"toolkit-print-{slug}-{theme}"
        render(0).save(prefix.with_suffix(".png"), optimize=True)
        frames = [gif_frame(render((-direction * x) % period)) for x in range(0, period, 5)]
        frames[0].save(prefix.with_suffix(".gif"), save_all=True, append_images=frames[1:],
                       duration=80, disposal=2, transparency=0, background=0, loop=0, optimize=False)


def main():
    ET.register_namespace("", SVG[1:-1])
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    for theme, palette in THEMES.items():
        with Image.open(ASSETS / "harry-lagto-print-poster.png") as poster:
            ink_layer(poster, palette[0]).save(ASSETS / f"hero-ink-{theme}.png", optimize=True)
        renders = {
            "about": about(palette),
            "work": work(palette),
            "syncra": syncra(palette),
            "recognition": editorial_heading("RECOGNITION", "COMPETITIONS / ACADEMIC HONORS", 585, "award", palette),
            "activity": editorial_heading("GITHUB ACTIVITY", "CONTRIBUTIONS / STREAK / LANGUAGES", 585, "bars", palette),
            "toolkit": editorial_heading("TOOLKIT", "INTERFACES / SYSTEMS & DATA / MOBILE & DESIGN", 399, "matrix", palette),
        }
        for name, panel in renders.items():
            panel.save(ASSETS / f"section-ink-{name}-{theme}.png", optimize=True)
        toolkit_rows(theme, palette)


if __name__ == "__main__":
    main()
