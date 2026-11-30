from PIL import Image, ImageDraw


def draw_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Background rounded square
    pad = int(size * 0.06)
    d.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=int(size * 0.22),
        fill=(32, 74, 135, 255),
    )

    # Table top
    cx = size // 2
    table_w = int(size * 0.66)
    table_h = int(size * 0.11)
    top_y = int(size * 0.46)
    d.rounded_rectangle(
        [
            cx - table_w // 2,
            top_y - table_h // 2,
            cx + table_w // 2,
            top_y + table_h // 2,
        ],
        radius=int(table_h * 0.5),
        fill=(236, 243, 251, 255),
    )

    # Table stem
    stem_w = int(size * 0.08)
    stem_h = int(size * 0.18)
    stem_top = top_y + table_h // 2
    d.rounded_rectangle(
        [
            cx - stem_w // 2,
            stem_top,
            cx + stem_w // 2,
            stem_top + stem_h,
        ],
        radius=int(stem_w * 0.45),
        fill=(236, 243, 251, 255),
    )

    # Table base
    base_w = int(size * 0.36)
    base_h = int(size * 0.08)
    base_y = stem_top + stem_h + int(size * 0.02)
    d.rounded_rectangle(
        [
            cx - base_w // 2,
            base_y - base_h // 2,
            cx + base_w // 2,
            base_y + base_h // 2,
        ],
        radius=int(base_h * 0.5),
        fill=(236, 243, 251, 255),
    )

    # Dish bell (cloche) for service context
    cloche_r = int(size * 0.18)
    cloche_cy = int(size * 0.31)
    d.pieslice(
        [
            cx - cloche_r,
            cloche_cy - cloche_r,
            cx + cloche_r,
            cloche_cy + cloche_r,
        ],
        start=180,
        end=360,
        fill=(255, 200, 86, 255),
    )

    # Cloche handle
    handle_r = int(size * 0.03)
    d.ellipse(
        [
            cx - handle_r,
            cloche_cy - cloche_r - int(size * 0.03),
            cx + handle_r,
            cloche_cy - cloche_r + int(size * 0.03),
        ],
        fill=(255, 200, 86, 255),
    )

    return img


def main() -> None:
    base = draw_icon(256)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    base.save("img/mesa_atendimento.ico", sizes=sizes)
    base.save("img/mesa_atendimento.png")


if __name__ == "__main__":
    main()
