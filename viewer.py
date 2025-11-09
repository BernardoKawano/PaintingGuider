import argparse
import tkinter as tk
from dataclasses import replace
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from typing import Dict, Tuple

from PIL import Image, ImageTk

from color_analysis import (
    SimilarityResult,
    compute_cell_colors,
    compute_similarity,
    render_highlighted_image,
)
from grid_overlay import GridConfig, apply_grid


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Visualizador interativo com grade e destaque por similaridade de cor."
    )
    parser.add_argument("imagem", type=Path, nargs="?", help="Caminho da imagem de entrada.")
    parser.add_argument(
        "--h",
        "--horizontal",
        dest="horizontal",
        type=int,
        required=True,
        help="Quantidade de quadrados horizontalmente.",
    )
    parser.add_argument(
        "--v",
        "--vertical",
        dest="vertical",
        type=int,
        required=True,
        help="Quantidade de quadrados verticalmente.",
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
        dest="tolerance",
        type=float,
        default=30.0,
        help="Tolerância inicial de similaridade (0 a 441).",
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


def parse_color(value: str) -> Tuple[int, int, int]:
    parts = value.split(",")
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("Cor deve conter três componentes separados por vírgula.")
    try:
        return tuple(int(part) for part in parts)  # type: ignore[return-value]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Componentes de cor devem ser inteiros.") from exc


def parse_window_size(value: str) -> Tuple[int, int]:
    parts = value.split(",")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError("Informe largura e altura separados por vírgula.")
    try:
        width, height = (int(part) for part in parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Dimensões devem ser inteiras.") from exc
    if width < 0 or height < 0:
        raise argparse.ArgumentTypeError("Dimensões não podem ser negativas.")
    return width, height


def create_interactive_viewer(
    path: Path,
    config: GridConfig,
    window_size: Tuple[int, int],
    initial_tolerance: float,
) -> None:
    base_image = Image.open(path)
    cell_colors = compute_cell_colors(
        base_image,
        config.horizontal_cells,
        config.vertical_cells,
        config.offset_x,
        config.offset_y,
    )

    effective_window = window_size
    if effective_window == (0, 0):
        effective_window = (min(1280, base_image.width), min(720, base_image.height))

    scaled_image = base_image.copy()
    scaled_image.thumbnail(effective_window, Image.Resampling.LANCZOS)

    scale_x = scaled_image.size[0] / base_image.size[0]
    scale_y = scaled_image.size[1] / base_image.size[1]

    display_config = replace(
        config,
        offset_x=config.offset_x * scale_x,
        offset_y=config.offset_y * scale_y,
    )
    grid_display = apply_grid(scaled_image, display_config)

    root = tk.Tk()
    root.title("Visualizador Interativo - Pintura por Quadrantes")
    root.configure(padx=12, pady=12)

    move_button: ttk.Button | None = None

    state: Dict[str, object] = {
        "base_image": base_image,
        "scaled_image": scaled_image,
        "grid_display": grid_display,
        "cell_colors": cell_colors,
        "tolerance": initial_tolerance,
        "selection": None,
        "highlight_photo": None,
        "highlight_base": None,
        "scale_x": scale_x,
        "scale_y": scale_y,
        "grid_photo": None,
        "grid_canvas": None,
        "highlight_canvas": None,
        "zoom": 1.0,
        "move_mode": False,
        "drag_origin_canvas": None,
        "drag_origin_offset": None,
        "config": config,
    }

    container = ttk.Frame(root)
    container.pack(fill=tk.BOTH, expand=True)

    status_var = tk.StringVar(value="Nenhum quadrado selecionado.")
    coord_var = tk.StringVar(value="")

    def zoom_image(image: Image.Image, zoom_factor: float) -> Image.Image:
        if zoom_factor == 1.0:
            return image
        width = max(1, int(image.width * zoom_factor))
        height = max(1, int(image.height * zoom_factor))
        return image.resize((width, height), Image.Resampling.NEAREST)

    def refresh_grid_canvas() -> None:
        grid_canvas = state["grid_canvas"]
        if not isinstance(grid_canvas, tk.Canvas):
            return
        base = state["grid_display"]
        assert isinstance(base, Image.Image)
        zoom_factor = state["zoom"]  # type: ignore[index]
        display_image = zoom_image(base, zoom_factor)
        state["grid_display_size"] = display_image.size  # type: ignore[index]
        photo = ImageTk.PhotoImage(display_image)
        state["grid_photo"] = photo
        grid_canvas.delete("all")
        grid_canvas.create_image(0, 0, anchor=tk.NW, image=photo)
        grid_canvas.config(scrollregion=(0, 0, display_image.size[0], display_image.size[1]))

    def refresh_highlight_canvas() -> None:
        highlight_canvas = state["highlight_canvas"]
        if not isinstance(highlight_canvas, tk.Canvas):
            return
        base = state.get("highlight_base")
        highlight_canvas.delete("all")
        if not isinstance(base, Image.Image):
            highlight_canvas.config(scrollregion=(0, 0, 0, 0))
            return
        zoom_factor = state["zoom"]  # type: ignore[index]
        display_image = zoom_image(base, zoom_factor)
        photo = ImageTk.PhotoImage(display_image)
        state["highlight_photo"] = photo
        highlight_canvas.create_image(0, 0, anchor=tk.NW, image=photo)
        highlight_canvas.config(scrollregion=(0, 0, display_image.size[0], display_image.size[1]))
    def apply_zoom_change(direction: int) -> None:
        current_zoom = state["zoom"]  # type: ignore[index]
        step = 1.1 if direction > 0 else 0.9
        new_zoom = max(0.5, min(4.0, current_zoom * step))
        if abs(new_zoom - current_zoom) < 1e-6:
            return
        state["zoom"] = new_zoom
        refresh_grid_canvas()
        refresh_highlight_canvas()

    def on_mousewheel(event: tk.Event) -> None:
        if hasattr(event, "delta") and event.delta != 0:
            direction = 1 if event.delta > 0 else -1
            apply_zoom_change(direction)

    def on_mousewheel_up(event: tk.Event) -> None:
        apply_zoom_change(1)

    def on_mousewheel_down(event: tk.Event) -> None:
        apply_zoom_change(-1)

    def update_control_entries() -> None:
        current_config: GridConfig = state["config"]  # type: ignore[assignment]
        horizontal_var.set(str(current_config.horizontal_cells))
        vertical_var.set(str(current_config.vertical_cells))
        actual_cell_width = base_image.width / current_config.horizontal_cells
        actual_cell_height = base_image.height / current_config.vertical_cells
        cell_size_var.set(f"{min(actual_cell_width, actual_cell_height):.2f}")
        offset_x_var.set(f"{current_config.offset_x:.2f}")
        offset_y_var.set(f"{current_config.offset_y:.2f}")
        dimensions_var.set(
            f"Tamanho estimado: {actual_cell_width:.2f}px (X) × {actual_cell_height:.2f}px (Y)"
        )

    def recompute_after_config(updated_config: GridConfig) -> None:
        state["config"] = updated_config
        state["cell_colors"] = compute_cell_colors(
            base_image,
            updated_config.horizontal_cells,
            updated_config.vertical_cells,
            updated_config.offset_x,
            updated_config.offset_y,
        )
        display_config = replace(
            updated_config,
            offset_x=updated_config.offset_x * state["scale_x"],  # type: ignore[index]
            offset_y=updated_config.offset_y * state["scale_y"],  # type: ignore[index]
        )
        state["grid_display"] = apply_grid(scaled_image, display_config)
        refresh_grid_canvas()
        if state["selection"] is not None:
            similarity = compute_similarity(
                state["cell_colors"],  # type: ignore[arg-type]
                selected=state["selection"],  # type: ignore[arg-type]
                tolerance=state["tolerance"],  # type: ignore[arg-type]
            )
            update_highlight(similarity, override_status=False)
        else:
            state["highlight_base"] = None
            refresh_highlight_canvas()
        update_control_entries()

    def update_highlight(similarity: SimilarityResult, override_status: bool = True) -> None:
        current_config: GridConfig = state["config"]  # type: ignore[assignment]
        selected_color = state["cell_colors"][similarity.selected]  # type: ignore[index]
        highlighted = render_highlighted_image(
            original=state["base_image"],  # type: ignore[arg-type]
            config_cells=(current_config.horizontal_cells, current_config.vertical_cells),
            similar_cells=[similarity.selected, *similarity.similar],
            offset_x=current_config.offset_x,
            offset_y=current_config.offset_y,
            selected_color=selected_color,
        )
        scaled_size = state["scaled_image"].size  # type: ignore[index]
        highlighted = highlighted.resize(scaled_size, Image.Resampling.NEAREST)
        state["highlight_base"] = highlighted
        refresh_highlight_canvas()
        if override_status:
            status_var.set(
                f"Selecionado: {similarity.selected} | "
                f"Similares: {len(similarity.similar)} | "
                f"Tolerância: {similarity.tolerance:.1f}"
            )
        coord_var.set(f"Quadrado: X={similarity.selected[0]} Y={similarity.selected[1]}")

    def on_canvas_click(event: tk.Event) -> None:
        current_config: GridConfig = state["config"]  # type: ignore[assignment]
        grid_canvas = state["grid_canvas"]
        assert isinstance(grid_canvas, tk.Canvas)
        canvas_x = grid_canvas.canvasx(event.x)
        canvas_y = grid_canvas.canvasy(event.y)
        display_x = canvas_x / state["zoom"]  # type: ignore[index]
        display_y = canvas_y / state["zoom"]  # type: ignore[index]
        x = display_x / state["scale_x"]  # type: ignore[index]
        y = display_y / state["scale_y"]  # type: ignore[index]
        width, height = state["base_image"].size  # type: ignore[index]
        cell_width = width / current_config.horizontal_cells
        cell_height = height / current_config.vertical_cells
        col = int((x - current_config.offset_x) // cell_width)
        row = int((y - current_config.offset_y) // cell_height)
        if not (0 <= col < current_config.horizontal_cells and 0 <= row < current_config.vertical_cells):
            return

        if state["move_mode"]:
            return

        state["selection"] = (col, row)
        similarity = compute_similarity(
            state["cell_colors"],  # type: ignore[arg-type]
            selected=(col, row),
            tolerance=state["tolerance"],  # type: ignore[arg-type]
        )
        update_highlight(similarity)

    def on_grid_button_press(event: tk.Event) -> None:
        if state["move_mode"]:
            start_move_grade(event)
        else:
            on_canvas_click(event)

    def on_tolerance_change(value: str) -> None:
        state["tolerance"] = float(value)
        if state["selection"] is None:
            status_var.set(f"Tolerância atual: {state['tolerance']:.1f}. Selecione um quadrado.")
            return
        similarity = compute_similarity(
            state["cell_colors"],  # type: ignore[arg-type]
            selected=state["selection"],  # type: ignore[arg-type]
            tolerance=state["tolerance"],  # type: ignore[arg-type]
        )
        update_highlight(similarity)

    def reset_selection() -> None:
        state["selection"] = None
        state["highlight_base"] = None
        highlight_canvas = state["highlight_canvas"]
        assert isinstance(highlight_canvas, tk.Canvas)
        highlight_canvas.delete("all")
        highlight_canvas.config(scrollregion=(0, 0, 0, 0))
        state["highlight_photo"] = None
        status_var.set("Selecione um quadrado na seção 'Grade Interativa'.")
        coord_var.set("")
        refresh_highlight_canvas()

    def toggle_move_mode() -> None:
        nonlocal move_button
        state["move_mode"] = not state["move_mode"]
        if move_button is not None:
            move_button.configure(
                text="Concluir movimento" if state["move_mode"] else "Mover grade"
            )
        if state["move_mode"]:
            status_var.set("Modo mover grade ativo: arraste com o botão esquerdo para ajustar.")
        else:
            state["drag_origin_canvas"] = None
            state["drag_origin_offset"] = None
            if state["selection"] is not None:
                similarity = compute_similarity(
                    state["cell_colors"],  # type: ignore[arg-type]
                    selected=state["selection"],  # type: ignore[arg-type]
                    tolerance=state["tolerance"],  # type: ignore[arg-type]
                )
                update_highlight(similarity)
            else:
                status_var.set("Modo mover grade finalizado. Selecione um quadrado.")

    def start_move_grade(event: tk.Event) -> None:
        if not state["move_mode"]:
            return
        grid_canvas = state["grid_canvas"]
        if not isinstance(grid_canvas, tk.Canvas):
            return
        state["drag_origin_canvas"] = (grid_canvas.canvasx(event.x), grid_canvas.canvasy(event.y))
        current_config: GridConfig = state["config"]  # type: ignore[assignment]
        state["drag_origin_offset"] = (current_config.offset_x, current_config.offset_y)

    def drag_move_grade(event: tk.Event) -> None:
        if not state["move_mode"]:
            return
        grid_canvas = state["grid_canvas"]
        if not isinstance(grid_canvas, tk.Canvas):
            return
        origin_canvas = state["drag_origin_canvas"]
        origin_offset = state["drag_origin_offset"]
        if origin_canvas is None or origin_offset is None:
            return

        current_canvas_pos = (grid_canvas.canvasx(event.x), grid_canvas.canvasy(event.y))
        delta_canvas_x = current_canvas_pos[0] - origin_canvas[0]
        delta_canvas_y = current_canvas_pos[1] - origin_canvas[1]
        zoom_factor = state["zoom"]  # type: ignore[index]
        delta_display_x = delta_canvas_x / zoom_factor
        delta_display_y = delta_canvas_y / zoom_factor
        delta_base_x = delta_display_x / state["scale_x"]  # type: ignore[index]
        delta_base_y = delta_display_y / state["scale_y"]  # type: ignore[index]

        new_offset_x = origin_offset[0] + delta_base_x
        new_offset_y = origin_offset[1] + delta_base_y

        current_config: GridConfig = state["config"]  # type: ignore[assignment]
        updated_config = GridConfig(
            horizontal_cells=current_config.horizontal_cells,
            vertical_cells=current_config.vertical_cells,
            line_color=current_config.line_color,
            line_opacity=current_config.line_opacity,
            line_width=current_config.line_width,
            offset_x=new_offset_x,
            offset_y=new_offset_y,
        )

        try:
            updated_config.validate(base_image.size)
        except ValueError:
            return

        recompute_after_config(updated_config)
        status_var.set(f"Modo mover grade: offset X={new_offset_x:.2f}, Y={new_offset_y:.2f}")

    def end_move_grade(_: tk.Event) -> None:
        if not state["move_mode"]:
            return
        state["drag_origin_canvas"] = None
        state["drag_origin_offset"] = None

    top_controls = ttk.Frame(container)
    top_controls.pack(fill=tk.X, pady=(0, 16))

    slider_label = ttk.Label(top_controls, text="Tolerância (distância RGB):")
    slider_label.pack()

    slider = tk.Scale(
        top_controls,
        from_=0,
        to=441,
        orient=tk.HORIZONTAL,
        length=320,
        resolution=1,
        command=on_tolerance_change,
    )
    slider.set(initial_tolerance)
    slider.pack(pady=(4, 0))

    status_label = ttk.Label(top_controls, textvariable=status_var, foreground="#444")
    status_label.pack(pady=(6, 0))

    coord_label = ttk.Label(top_controls, textvariable=coord_var, foreground="#666")
    coord_label.pack()

    config_frame = ttk.Frame(container)
    config_frame.pack(pady=(0, 16), anchor=tk.CENTER)

    for col in range(7):
        config_frame.grid_columnconfigure(col, weight=1)

    ttk.Label(config_frame, text="Quadrados X").grid(row=0, column=0, pady=(0, 2))
    horizontal_var = tk.StringVar(value=str(config.horizontal_cells))
    h_entry = ttk.Entry(config_frame, textvariable=horizontal_var, width=6, justify="center")
    h_entry.grid(row=1, column=0, padx=6)

    ttk.Label(config_frame, text="Quadrados Y").grid(row=0, column=1, pady=(0, 2))
    vertical_var = tk.StringVar(value=str(config.vertical_cells))
    v_entry = ttk.Entry(config_frame, textvariable=vertical_var, width=6, justify="center")
    v_entry.grid(row=1, column=1, padx=6)

    cell_width = base_image.width / config.horizontal_cells
    cell_height = base_image.height / config.vertical_cells
    cell_size_var = tk.StringVar(value=f"{min(cell_width, cell_height):.2f}")
    ttk.Label(config_frame, text="Tamanho alvo (px)").grid(row=0, column=2, pady=(0, 2))
    size_entry = ttk.Entry(config_frame, textvariable=cell_size_var, width=10, justify="center")
    size_entry.grid(row=1, column=2, padx=6)

    offset_x_var = tk.StringVar(value=f"{config.offset_x:.2f}")
    offset_y_var = tk.StringVar(value=f"{config.offset_y:.2f}")
    ttk.Label(config_frame, text="Offset X (px)").grid(row=0, column=3, pady=(0, 2))
    offset_x_entry = ttk.Entry(config_frame, textvariable=offset_x_var, width=8, justify="center")
    offset_x_entry.grid(row=1, column=3, padx=6)

    ttk.Label(config_frame, text="Offset Y (px)").grid(row=0, column=4, pady=(0, 2))
    offset_y_entry = ttk.Entry(config_frame, textvariable=offset_y_var, width=8, justify="center")
    offset_y_entry.grid(row=1, column=4, padx=6)

    apply_button = ttk.Button(config_frame, text="Aplicar", command=lambda: apply_new_configuration())
    apply_button.grid(row=1, column=5, padx=8)

    reset_button = ttk.Button(config_frame, text="Limpar seleção", command=reset_selection)
    reset_button.grid(row=1, column=6, padx=8)

    move_button = ttk.Button(config_frame, text="Mover grade", command=toggle_move_mode)
    move_button.grid(row=3, column=0, columnspan=7, pady=(8, 0))

    dimensions_var = tk.StringVar(
        value=f"Tamanho estimado: {cell_width:.2f}px (X) × {cell_height:.2f}px (Y)"
    )
    ttk.Label(config_frame, textvariable=dimensions_var, foreground="#555").grid(
        row=2, column=0, columnspan=7, pady=(8, 0)
    )

    update_control_entries()

    def apply_new_configuration() -> None:
        current_config: GridConfig = state["config"]  # type: ignore[assignment]
        new_horizontal = current_config.horizontal_cells
        new_vertical = current_config.vertical_cells

        try:
            size_text = cell_size_var.get().strip()
            offset_x_text = offset_x_var.get().strip()
            offset_y_text = offset_y_var.get().strip()
            if size_text:
                target_size = float(size_text)
                if target_size <= 0:
                    raise ValueError
                new_horizontal = max(1, round(base_image.width / target_size))
                new_vertical = max(1, round(base_image.height / target_size))
            else:
                new_horizontal = int(horizontal_var.get())
                new_vertical = int(vertical_var.get())
            offset_x = float(offset_x_text) if offset_x_text else 0.0
            offset_y = float(offset_y_text) if offset_y_text else 0.0
        except ValueError:
            messagebox.showerror(
                "Configuração inválida",
                "Revise os valores informados para o tamanho dos quadrados e quantidades em X/Y.",
            )
            return

        if new_horizontal <= 0 or new_vertical <= 0:
            messagebox.showerror("Configuração inválida", "Os valores de quadrados devem ser positivos.")
            return

        updated_config = GridConfig(
            horizontal_cells=new_horizontal,
            vertical_cells=new_vertical,
            line_color=current_config.line_color,
            line_opacity=current_config.line_opacity,
            line_width=current_config.line_width,
            offset_x=offset_x,
            offset_y=offset_y,
        )

        try:
            updated_config.validate(base_image.size)
        except ValueError as exc:
            messagebox.showerror("Configuração inválida", str(exc))
            return

        recompute_after_config(updated_config)

    def on_highlight_motion(event: tk.Event) -> None:
        highlight_canvas = state["highlight_canvas"]
        if not isinstance(highlight_canvas, tk.Canvas):
            return
        zoom_factor = state["zoom"]  # type: ignore[index]
        canvas_x = highlight_canvas.canvasx(event.x)
        canvas_y = highlight_canvas.canvasy(event.y)
        display_x = canvas_x / zoom_factor
        display_y = canvas_y / zoom_factor
        scaled_width, scaled_height = state["scaled_image"].size  # type: ignore[index]
        if display_x < 0 or display_y < 0 or display_x >= scaled_width or display_y >= scaled_height:
            coord_var.set("")
            return
        base_width, base_height = state["base_image"].size  # type: ignore[index]
        base_x = display_x / scaled_width * base_width
        base_y = display_y / scaled_height * base_height
        current_config: GridConfig = state["config"]  # type: ignore[assignment]
        cell_width = base_width / current_config.horizontal_cells
        cell_height = base_height / current_config.vertical_cells
        col = int(base_x // cell_width)
        row = int(base_y // cell_height)
        adj_x = base_x - current_config.offset_x
        adj_y = base_y - current_config.offset_y
        col = int(adj_x // cell_width)
        row = int(adj_y // cell_height)
        if 0 <= col < current_config.horizontal_cells and 0 <= row < current_config.vertical_cells:
            coord_var.set(f"Quadrado: X={col} Y={row}")
        else:
            coord_var.set("")

    def on_highlight_leave(_: tk.Event) -> None:
        coord_var.set("")

    def start_pan_grid(event: tk.Event) -> None:
        canvas = state["grid_canvas"]
        if isinstance(canvas, tk.Canvas):
            canvas.scan_mark(event.x, event.y)

    def pan_grid(event: tk.Event) -> None:
        canvas = state["grid_canvas"]
        if isinstance(canvas, tk.Canvas):
            canvas.scan_dragto(event.x, event.y, gain=1)

    def start_pan_highlight(event: tk.Event) -> None:
        canvas = state["highlight_canvas"]
        if isinstance(canvas, tk.Canvas):
            canvas.scan_mark(event.x, event.y)

    def pan_highlight(event: tk.Event) -> None:
        canvas = state["highlight_canvas"]
        if isinstance(canvas, tk.Canvas):
            canvas.scan_dragto(event.x, event.y, gain=1)

    columns_container = ttk.Frame(container)
    columns_container.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

    left_frame = ttk.Frame(columns_container)
    left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

    right_frame = ttk.Frame(columns_container)
    right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    ttk.Label(left_frame, text="Imagem Original / Grade (clicável)", font=("Segoe UI", 11, "bold")).pack(anchor=tk.CENTER, pady=(0, 6))
    ttk.Label(right_frame, text="Quadrados em evidência", font=("Segoe UI", 11, "bold")).pack(anchor=tk.CENTER, pady=(0, 6))

    def build_scrollable_canvas(parent: ttk.Frame) -> tk.Canvas:
        canvas_frame = ttk.Frame(parent)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        canvas = tk.Canvas(
            canvas_frame,
            highlightthickness=0,
            bd=0,
            background="#000000",
        )
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        y_scroll = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=canvas.yview)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        x_scroll = ttk.Scrollbar(parent, orient=tk.HORIZONTAL, command=canvas.xview)
        x_scroll.pack(fill=tk.X, pady=(2, 0))

        canvas.configure(xscrollcommand=x_scroll.set, yscrollcommand=y_scroll.set)
        return canvas

    grid_canvas = build_scrollable_canvas(left_frame)
    highlight_canvas = build_scrollable_canvas(right_frame)

    highlight_canvas.configure(background="#1b1b1b")

    state["grid_canvas"] = grid_canvas
    state["highlight_canvas"] = highlight_canvas

    refresh_grid_canvas()
    refresh_highlight_canvas()

    grid_canvas.bind("<ButtonPress-1>", on_grid_button_press)
    grid_canvas.bind("<B1-Motion>", drag_move_grade)
    grid_canvas.bind("<ButtonRelease-1>", end_move_grade)
    grid_canvas.bind("<ButtonPress-3>", start_pan_grid)
    grid_canvas.bind("<B3-Motion>", pan_grid)
    grid_canvas.bind("<MouseWheel>", on_mousewheel)
    grid_canvas.bind("<Button-4>", on_mousewheel_up)
    grid_canvas.bind("<Button-5>", on_mousewheel_down)

    highlight_canvas.bind("<Motion>", on_highlight_motion)
    highlight_canvas.bind("<Leave>", on_highlight_leave)
    highlight_canvas.bind("<ButtonPress-3>", start_pan_highlight)
    highlight_canvas.bind("<B3-Motion>", pan_highlight)
    highlight_canvas.bind("<MouseWheel>", on_mousewheel)
    highlight_canvas.bind("<Button-4>", on_mousewheel_up)
    highlight_canvas.bind("<Button-5>", on_mousewheel_down)

    root.mainloop()


def select_image_path(default_path: Path | None = None) -> Path | None:
    root = tk.Tk()
    root.withdraw()
    initial_dir = str(default_path.parent) if default_path else ""
    filetypes = [
        ("Imagens", "*.png;*.jpg;*.jpeg;*.bmp;*.tif;*.tiff"),
        ("Todos os arquivos", "*.*"),
    ]
    filename = filedialog.askopenfilename(
        title="Selecione a imagem para grade",
        initialdir=initial_dir,
        filetypes=filetypes,
    )
    root.destroy()
    if not filename:
        messagebox.showinfo("Seleção cancelada", "Nenhuma imagem foi selecionada.")
        return None
    return Path(filename)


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

    create_interactive_viewer(image_path, config, window_size, args.tolerance)


if __name__ == "__main__":
    main()

