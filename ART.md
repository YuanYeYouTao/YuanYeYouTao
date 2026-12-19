# The grasslands

The header is an AI-assisted fan illustration of the cast and flower fields of [ASTLIBRA Revision](https://www.keizo.games/astlibra-revision). Character and scenery references come from KEIZO’s [official artwork](https://en.astlibrarevision.com/). The game and character designs belong to their respective creators.

The item sprites are from Kettoman’s [RPG Essentials](https://kettoman.itch.io/pixel-art-icons-rpg-essentials-16x16), released under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The selected sprites are stored as 16 × 16 grids in `assets/relics.json` so the SVGs work offline.

The activity rank and achievement art are custom to this profile. They measure GitHub activity and have no connection to Steam account records or official rankings.

## Activity card lettering and motion

[Jersey 10](https://github.com/scfried/soft-type-jersey) supplies the pixel lettering and [Crimson Pro](https://github.com/Fonthausen/CrimsonPro) the smaller captions. Both are distributed under the SIL Open Font License in `assets/fonts`. The card reuses glyph outlines within each SVG, so it needs no external fonts or scripts. The final frame is the default artwork. When motion is enabled, the XP counter and its 20 cells follow the same timeline.

The scheduled refresh only needs Python's standard library. To rebuild the glyph tables, install `@fontsource/jersey-10@5.3.1` and `@fontsource/crimson-pro@5.3.1` in a temporary directory. Run `uv run --with 'fonttools[woff]' python scripts/lettering.py /path/to/node_modules/@fontsource` from this repository.
