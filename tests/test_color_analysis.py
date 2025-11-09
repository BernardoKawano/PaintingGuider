from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent))

import pytest
from PIL import Image, ImageOps

from color_analysis import (
    SimilarityResult,
    compute_cell_colors,
    compute_similarity,
    render_highlighted_image,
)


@pytest.fixture()
def sample_image(tmp_path: Path) -> Path:
    path = tmp_path / "sample.png"
    image = Image.new("RGB", (4, 4))
    pixels = image.load()
    # Quadrantes com cores distintas
    for x in range(4):
        for y in range(4):
            if x < 2 and y < 2:
                pixels[x, y] = (100, 100, 100)
            elif x >= 2 and y < 2:
                pixels[x, y] = (110, 100, 90)
            elif x < 2 and y >= 2:
                pixels[x, y] = (200, 50, 50)
            else:
                pixels[x, y] = (10, 220, 30)
    image.save(path)
    return path


def test_compute_cell_colors_returns_average(sample_image: Path) -> None:
    image = Image.open(sample_image)
    averages = compute_cell_colors(image, horizontal_cells=2, vertical_cells=2)

    assert averages[(0, 0)] == (100, 100, 100)
    assert averages[(1, 0)] == (110, 100, 90)
    assert averages[(0, 1)] == (200, 50, 50)
    assert averages[(1, 1)] == (10, 220, 30)


def test_compute_similarity_filters_by_tolerance(sample_image: Path) -> None:
    image = Image.open(sample_image)
    averages = compute_cell_colors(image, 2, 2)

    result = compute_similarity(averages, selected=(0, 0), tolerance=20)
    assert isinstance(result, SimilarityResult)
    assert result.selected == (0, 0)
    assert result.similar == [(1, 0)]


def test_render_highlighted_image_preserves_selected_and_similar(sample_image: Path) -> None:
    image = Image.open(sample_image)
    highlighted = render_highlighted_image(
        original=image,
        config_cells=(2, 2),
        similar_cells=[(0, 0), (1, 0)],
        selected_color=(100, 100, 100),
    )

    # Quadrados selecionados mantém cores originais
    assert highlighted.getpixel((0, 0)) == (100, 100, 100)
    assert highlighted.getpixel((3, 1)) == (110, 100, 90)
    # Quadrados diferentes recebem tintura complementar
    complement = tuple(255 - channel for channel in (100, 100, 100))
    complement_dark = tuple(max(0, int(channel * 0.6)) for channel in complement)
    gray_region = ImageOps.grayscale(image.crop((2, 2, 4, 4)))
    expected_tint = ImageOps.colorize(gray_region, black=complement_dark, white=complement)
    assert highlighted.getpixel((2, 2)) == expected_tint.getpixel((0, 0))


def test_offsets_shift_cell_sampling(sample_image: Path) -> None:
    image = Image.open(sample_image)
    averages = compute_cell_colors(image, horizontal_cells=2, vertical_cells=2, offset_x=1.0, offset_y=0.0)

    assert averages[(0, 0)] == (105, 100, 95)
    assert averages[(1, 0)] == (110, 100, 90)
    assert averages[(0, 1)] == (105, 135, 40)
    assert averages[(1, 1)] == (10, 220, 30)


def test_render_highlighted_image_with_offset(sample_image: Path) -> None:
    image = Image.open(sample_image)
    highlighted = render_highlighted_image(
        original=image,
        config_cells=(2, 2),
        similar_cells=[(0, 0)],
        offset_x=1.0,
        offset_y=0.0,
        selected_color=(100, 100, 100),
    )

    assert highlighted.getpixel((1, 0)) == (100, 100, 100)
    assert highlighted.getpixel((2, 0)) == (110, 100, 90)
    assert highlighted.getpixel((0, 1)) != image.getpixel((0, 1))


