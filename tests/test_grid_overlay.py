from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent))

import pytest
from PIL import Image

from grid_overlay import GridConfig, apply_grid, overlay_grid


@pytest.fixture()
def temp_image(tmp_path: Path) -> Path:
    image_path = tmp_path / "entrada.png"
    image = Image.new("RGB", (10, 10), color=(0, 0, 0))
    image.save(image_path)
    return image_path


def test_overlay_draws_lines_on_expected_pixels(temp_image: Path, tmp_path: Path) -> None:
    output = tmp_path / "saida.png"
    config = GridConfig(horizontal_cells=2, vertical_cells=2, line_color=(255, 0, 0), line_opacity=255, line_width=1)

    overlay_grid(temp_image, output, config)

    result = Image.open(output)
    # Linhas esperadas nos pixels centrais
    assert result.getpixel((5, 0))[:3] == (255, 0, 0)
    assert result.getpixel((0, 5))[:3] == (255, 0, 0)
    # Região fora das linhas permanece escura
    assert result.getpixel((1, 1))[:3] == (0, 0, 0)


def test_invalid_config_raises(temp_image: Path, tmp_path: Path) -> None:
    output = tmp_path / "saida.png"
    config = GridConfig(horizontal_cells=0, vertical_cells=2)

    with pytest.raises(ValueError):
        overlay_grid(temp_image, output, config)


def test_apply_grid_returns_new_image_without_mutating_original(temp_image: Path) -> None:
    original = Image.open(temp_image)
    config = GridConfig(horizontal_cells=2, vertical_cells=2, line_color=(0, 255, 0), line_opacity=255, line_width=1)

    result = apply_grid(original, config)

    assert result is not original
    assert original.getpixel((1, 1)) == (0, 0, 0)
    assert result.getpixel((0, 5))[:3] == (0, 255, 0)



