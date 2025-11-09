from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Tuple

from PIL import Image, ImageDraw


@dataclass(frozen=True)
class GridConfig:
    horizontal_cells: int
    vertical_cells: int
    line_color: Tuple[int, int, int] = (255, 255, 255)
    line_opacity: int = 128
    line_width: int = 1
    offset_x: float = 0.0
    offset_y: float = 0.0

    def validate(self, image_size: Tuple[int, int]) -> None:
        width, height = image_size
        if self.horizontal_cells <= 0 or self.vertical_cells <= 0:
            raise ValueError("Cell counts must be positive.")
        if self.horizontal_cells > width or self.vertical_cells > height:
            raise ValueError("Cell counts exceed image pixel dimensions.")
        if any(channel < 0 or channel > 255 for channel in self.line_color):
            raise ValueError("Line color channels must be within 0-255.")
        if not (0 <= self.line_opacity <= 255):
            raise ValueError("Line opacity must be within 0-255.")
        if self.line_width <= 0:
            raise ValueError("Line width must be positive.")
        if not (-width <= self.offset_x <= width):
            raise ValueError("Horizontal offset must be within image width range.")
        if not (-height <= self.offset_y <= height):
            raise ValueError("Vertical offset must be within image height range.")


def _compute_grid_lines(image_size: Tuple[int, int], config: GridConfig) -> Iterable[Tuple[Tuple[int, int], Tuple[int, int]]]:
    width, height = image_size
    cell_width = width / config.horizontal_cells
    cell_height = height / config.vertical_cells

    for idx in range(-config.horizontal_cells, config.horizontal_cells * 2):
        x = round(config.offset_x + idx * cell_width)
        if 0 <= x <= width:
            yield (x, 0), (x, height)

    for idx in range(-config.vertical_cells, config.vertical_cells * 2):
        y = round(config.offset_y + idx * cell_height)
        if 0 <= y <= height:
            yield (0, y), (width, y)


def overlay_grid(
    image_path: Path | str,
    output_path: Path | str,
    config: GridConfig,
) -> Path:
    source_path = Path(image_path)
    destination_path = Path(output_path)
    image = Image.open(source_path)
    result = apply_grid(image, config)
    result.save(destination_path)
    return destination_path


def apply_grid(image: Image.Image, config: GridConfig) -> Image.Image:
    source = image.convert("RGBA")
    config.validate(source.size)

    overlay = Image.new("RGBA", source.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    rgba = (*config.line_color, config.line_opacity)

    for start, end in _compute_grid_lines(source.size, config):
        draw.line([start, end], fill=rgba, width=config.line_width)

    combined = Image.alpha_composite(source, overlay)
    return combined



