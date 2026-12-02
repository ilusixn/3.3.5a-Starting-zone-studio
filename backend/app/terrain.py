"""Height grids used by the world designer.

Imported grids come from ADT chunk centers. Synthetic grids are an explicit
design surface for a new map. They are not a claim that the client can load
the result.
"""

from __future__ import annotations

import math
import random

from .mapfmt import TILESIZE, AdtInfo, design_to_world
from .wzsp import TerrainGrid

TILE = TILESIZE


def from_adts(infos: list[AdtInfo], tile_coords: list[tuple[int, int]] | None = None) -> TerrainGrid:
    samples = []
    for info, _coord in zip(infos, tile_coords or [(0, 0)] * len(infos)):
        for chunk in info.chunks:
            if len(chunk.heights) < 81:
                continue
            # File position is world space. Design space is the inverse, so a
            # tile written here and read back lands on the same grid cells.
            x, y, _ = design_to_world(chunk.position[0], chunk.position[2], 0.0)
            samples.append((x, y, chunk.center_height, 1 if chunk.has_liquid else 0))
    if not samples:
        return TerrainGrid(source="adt", note="No MCVT heights were found in the imported ADTs.")
    xs = [s[0] for s in samples]
    ys = [s[1] for s in samples]
    origin_x, origin_y = min(xs), min(ys)
    cell = TILE / 16
    width = int((max(xs) - origin_x) / cell) + 1
    height = int((max(ys) - origin_y) / cell) + 1
    width = max(1, min(width, 256))
    height = max(1, min(height, 256))
    heights = [0.0] * (width * height)
    water = [0] * (width * height)
    filled = [0] * (width * height)
    for x, y, z, liquid in samples:
        cx = int(round((x - origin_x) / cell))
        cy = int(round((y - origin_y) / cell))
        if 0 <= cx < width and 0 <= cy < height:
            index = cy * width + cx
            heights[index] = z
            water[index] = liquid
            filled[index] = 1
    # Fill gaps with the nearest sampled height so later slope checks have a surface.
    last = next((heights[i] for i, flag in enumerate(filled) if flag), 0.0)
    for i, flag in enumerate(filled):
        if flag:
            last = heights[i]
        else:
            heights[i] = last
    return TerrainGrid(
        origin_x=origin_x, origin_y=origin_y, cell=cell, width=width, height=height,
        heights=heights, water=water, source="adt",
        note="Chunk-center heights from MCVT plus the MCNK height float. Gaps copy the previous sample.",
    )


def synthesize(biome: str, seed: int, tiles: int = 3) -> TerrainGrid:
    rng = random.Random(seed)
    samples = 16 * tiles
    cell = TILE / 16
    heights: list[float] = []
    water: list[int] = []
    for y in range(samples):
        for x in range(samples):
            nx = x / max(1, samples - 1)
            ny = y / max(1, samples - 1)
            h = _biome_height(biome, nx, ny, rng)
            heights.append(round(h, 3))
            water.append(1 if h < _water_line(biome) else 0)
    return TerrainGrid(
        origin_x=0, origin_y=0, cell=cell, width=samples, height=samples,
        heights=heights, water=water, source="synthetic",
        note=(
            f"Design heightfield for a {biome} starting zone, {tiles} ADT tiles on a side. "
            "This is the surface the layout is planned on. An ADT written from it is a structural file, "
            "not a client-verified map."
        ),
    )


def _water_line(biome: str) -> float:
    return {"coastal": 2.0, "wetland": 1.0, "lake": 0.5, "cave": -4.0}.get(biome, -8.0)


def _biome_height(biome: str, nx: float, ny: float, rng: random.Random) -> float:
    n = math.sin(nx * 6.0) * math.cos(ny * 5.0) * 2 + math.sin((nx + ny) * 13) * 0.6
    if biome == "coastal":
        shore = (nx - 0.15) * 28
        return shore + n
    if biome == "mountain":
        ridge = math.exp(-((nx - 0.7) ** 2) * 18) * 40 + math.exp(-((ny - 0.4) ** 2) * 10) * 18
        return 8 + ridge + n * 2
    if biome == "wetland":
        return 1.5 + math.sin(nx * 10) * 1.2 + math.sin(ny * 9) * 1.1
    if biome == "cave":
        bowl = -((nx - 0.5) ** 2 + (ny - 0.5) ** 2) * 30
        return bowl + 4
    if biome == "tundra":
        return 6 + ny * 10 + n
    if biome == "volcanic":
        cone = math.exp(-((nx - 0.62) ** 2 + (ny - 0.4) ** 2) * 22) * 36
        return 4 + cone + n
    if biome == "desert":
        dune = math.sin(nx * 9 + ny * 2) * 3
        return 3 + dune
    if biome == "jungle" or biome == "forest":
        return 4 + n * 3 + ny * 4
    if biome == "lake":
        basin = math.exp(-((nx - 0.55) ** 2 + (ny - 0.5) ** 2) * 16) * -8
        return 6 + basin + n
    if biome == "ruins":
        return 5 + n * 2 + (2 if nx > 0.6 else 0)
    return 4 + n * 2 + nx * 3


def sample(grid: TerrainGrid, x: float, y: float) -> tuple[float, bool]:
    if grid.width <= 0 or grid.height <= 0:
        return 0.0, False
    cx = int((x - grid.origin_x) / grid.cell)
    cy = int((y - grid.origin_y) / grid.cell)
    cx = max(0, min(grid.width - 1, cx))
    cy = max(0, min(grid.height - 1, cy))
    index = cy * grid.width + cx
    if index >= len(grid.heights):
        return 0.0, False
    wet = bool(grid.water[index]) if index < len(grid.water) else False
    return grid.heights[index], wet


def slope(grid: TerrainGrid, x: float, y: float) -> float:
    h, _ = sample(grid, x, y)
    hx, _ = sample(grid, x + grid.cell, y)
    hy, _ = sample(grid, x, y + grid.cell)
    return math.hypot(hx - h, hy - h) / max(grid.cell, 1)


def grid_bounds(grid: TerrainGrid) -> tuple[float, float, float, float]:
    if grid.width <= 0:
        return 0, 0, 100, 100
    return (
        grid.origin_x,
        grid.origin_y,
        grid.origin_x + grid.cell * (grid.width - 1),
        grid.origin_y + grid.cell * (grid.height - 1),
    )
