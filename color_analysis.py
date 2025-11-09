from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple

from PIL import Image, ImageOps


CellIndex = Tuple[int, int]


@dataclass(frozen=True)
class SimilarityResult:
    selected: CellIndex
    similar: List[CellIndex]
    tolerance: float


def compute_cell_colors(
    image: Image.Image,
    horizontal_cells: int,
    vertical_cells: int,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
) -> Dict[CellIndex, Tuple[int, int, int]]:
    width, height = image.size
    cell_width = width / horizontal_cells
    cell_height = height / vertical_cells

    pixels = image.convert("RGB")
    averages: Dict[CellIndex, Tuple[int, int, int]] = {}

    for h in range(horizontal_cells):
        for v in range(vertical_cells):
            left = round(offset_x + h * cell_width)
            right = round(offset_x + (h + 1) * cell_width)
            top = round(offset_y + v * cell_height)
            bottom = round(offset_y + (v + 1) * cell_height)
            left_clamped = max(0, min(width, left))
            right_clamped = max(0, min(width, right))
            top_clamped = max(0, min(height, top))
            bottom_clamped = max(0, min(height, bottom))
            if left_clamped >= right_clamped or top_clamped >= bottom_clamped:
                averages[(h, v)] = (0, 0, 0)
                continue
            region = pixels.crop((left_clamped, top_clamped, right_clamped, bottom_clamped))
            averages[(h, v)] = _compute_average_color(region)

    return averages


def _compute_average_color(region: Image.Image) -> Tuple[int, int, int]:
    pixels = list(region.getdata())
    if not pixels:
        return 0, 0, 0
    r_sum = sum(pixel[0] for pixel in pixels)
    g_sum = sum(pixel[1] for pixel in pixels)
    b_sum = sum(pixel[2] for pixel in pixels)
    count = len(pixels)
    return r_sum // count, g_sum // count, b_sum // count


def compute_similarity(
    cell_colors: Dict[CellIndex, Tuple[int, int, int]],
    selected: CellIndex,
    tolerance: float,
) -> SimilarityResult:
    selected_color = cell_colors[selected]
    similar: List[CellIndex] = []

    for cell, color in cell_colors.items():
        if cell == selected:
            continue
        if _color_distance(selected_color, color) <= tolerance:
            similar.append(cell)

    return SimilarityResult(selected=selected, similar=similar, tolerance=tolerance)


def _color_distance(a: Tuple[int, int, int], b: Tuple[int, int, int]) -> float:
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5


def render_highlighted_image(
    original: Image.Image,
    config_cells: Tuple[int, int],
    similar_cells: Iterable[CellIndex],
    offset_x: float = 0.0,
    offset_y: float = 0.0,
    selected_color: Tuple[int, int, int] | None = None,
) -> Image.Image:
    horizontal_cells, vertical_cells = config_cells
    width, height = original.size
    cell_width = width / horizontal_cells
    cell_height = height / vertical_cells

    base_rgb = original.convert("RGB")
    grayscale = ImageOps.grayscale(original)
    highlighted = Image.new("RGB", original.size)

    if selected_color is None:
        selected_color = (128, 128, 128)
    complement = tuple(255 - channel for channel in selected_color)
    complement_dark = tuple(max(0, int(channel * 0.6)) for channel in complement)

    highlight_set = set(similar_cells)

    for h in range(horizontal_cells):
        for v in range(vertical_cells):
            left = round(offset_x + h * cell_width)
            right = round(offset_x + (h + 1) * cell_width)
            top = round(offset_y + v * cell_height)
            bottom = round(offset_y + (v + 1) * cell_height)
            left_clamped = max(0, min(width, left))
            right_clamped = max(0, min(width, right))
            top_clamped = max(0, min(height, top))
            bottom_clamped = max(0, min(height, bottom))
            box = (left_clamped, top_clamped, right_clamped, bottom_clamped)

            if left_clamped >= right_clamped or top_clamped >= bottom_clamped:
                continue

            region_box = (left_clamped, top_clamped, right_clamped, bottom_clamped)

            if (h, v) in highlight_set:
                region = base_rgb.crop(region_box)
                highlighted.paste(region, region_box)
            else:
                region_gray = grayscale.crop(region_box)
                tinted = ImageOps.colorize(
                    region_gray,
                    black=complement_dark,
                    white=complement,
                )
                highlighted.paste(tinted, region_box)

    return highlighted


