"""Generate the two local glyph sets from Fontsource once, outside scheduled runs."""

import json
import string
from pathlib import Path
from sys import argv

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont


def glyphs(source, name, weight):
    font = TTFont(source / name / "files" / f"{name}-latin-{weight}-normal.woff2")
    cmap = font.getBestCmap()
    shapes = font.getGlyphSet()
    table = {}
    for char in string.ascii_letters + string.digits + string.punctuation + " ·–":
        glyph = shapes[cmap[ord(char)]]
        path = SVGPathPen(shapes, ntos=lambda n: str(round(n)))
        glyph.draw(TransformPen(path, (1, 0, 0, -1, 0, 0)))
        table[char] = [glyph.width, path.getCommands()]
    return {"units": font["head"].unitsPerEm, "glyphs": table}


if __name__ == "__main__":
    directory = Path(argv[1])
    output = Path(__file__).resolve().parents[1] / "assets/fonts"
    for face, weight in [("crimson-pro", 600), ("jersey-10", 400)]:
        data = glyphs(directory, face, weight)
        (output / f"{face}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
