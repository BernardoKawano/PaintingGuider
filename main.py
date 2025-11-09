import argparse
from pathlib import Path

from grid_overlay import GridConfig
from viewer import (
    create_interactive_viewer,
    parse_color,
    parse_window_size,
    select_image_path,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Launcher do visualizador interativo de grade."
    )
    parser.add_argument(
        "--imagem",
        dest="imagem",
        type=Path,
        help="Caminho da imagem de entrada (opcional). Se omitido, será solicitado via janela.",
    )
    parser.add_argument(
        "--h",
        "--horizontal",
        dest="horizontal",
        type=int,
        default=40,
        help="Quantidade de quadrados horizontalmente. Padrão 40.",
    )
    parser.add_argument(
        "--v",
        "--vertical",
        dest="vertical",
        type=int,
        default=60,
        help="Quantidade de quadrados verticalmente. Padrão 60.",
    )
    parser.add_argument(
        "--cor",
        dest="cor",
        type=str,
        default="255,255,255",
        help="Cor da linha RGB separada por vírgula. Padrão 255,255,255.",
    )
    parser.add_argument(
        "--opacidade",
        dest="opacidade",
        type=int,
        default=128,
        help="Opacidade da linha (0-255). Padrão 128.",
    )
    parser.add_argument(
        "--largura",
        dest="largura",
        type=int,
        default=1,
        help="Espessura da linha em pixels. Padrão 1.",
    )
    parser.add_argument(
        "--tamanho-janela",
        dest="window_size",
        type=str,
        default="0,0",
        help="Define largura,altura máximas para exibição (0 mantém original).",
    )
    parser.add_argument(
        "--tolerancia-inicial",
        dest="tolerancia",
        type=float,
        default=30.0,
        help="Tolerância inicial de similaridade (0 a 441). Padrão 30.",
    )
    parser.add_argument(
        "--offset-x",
        dest="offset_x",
        type=float,
        default=0.0,
        help="Offset horizontal inicial da grade em pixels.",
    )
    parser.add_argument(
        "--offset-y",
        dest="offset_y",
        type=float,
        default=0.0,
        help="Offset vertical inicial da grade em pixels.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    color = parse_color(args.cor)
    window_size = parse_window_size(args.window_size)
    image_path = args.imagem or select_image_path()
    if image_path is None:
        return

    config = GridConfig(
        horizontal_cells=args.horizontal,
        vertical_cells=args.vertical,
        line_color=color,
        line_opacity=args.opacidade,
        line_width=args.largura,
        offset_x=args.offset_x,
        offset_y=args.offset_y,
    )

    create_interactive_viewer(image_path, config, window_size, args.tolerancia)


if __name__ == "__main__":
    main()

