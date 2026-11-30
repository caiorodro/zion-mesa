"""
Gera o ícone app_garcom.ico com múltiplos tamanhos (16, 32, 48, 64, 128, 256).
Tema: bandeja de garçom com cloche, cores quentes de restaurante.
"""
import math
from PIL import Image, ImageDraw

# Paleta de cores
BG_COLOR       = (28, 40, 60)       # azul-marinho escuro
PLATE_COLOR    = (240, 230, 210)     # marfim/creme
DOME_COLOR     = (200, 190, 170)     # prata quente
DOME_SHINE     = (255, 250, 240)     # reflexo
TRAY_COLOR     = (160, 140, 110)     # bronze
GOLD_COLOR     = (212, 175, 55)      # dourado
HANDLE_COLOR   = (180, 155, 90)      # cabo dourado


def draw_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    s = size

    # ── Fundo circular ──────────────────────────────────────────────────────
    pad = round(s * 0.04)
    draw.ellipse([pad, pad, s - pad - 1, s - pad - 1],
                 fill=BG_COLOR, outline=GOLD_COLOR,
                 width=max(1, round(s * 0.03)))

    cx = s / 2
    cy = s / 2

    # ── Bandeja (elipse achatada) ────────────────────────────────────────────
    tray_w = s * 0.72
    tray_h = s * 0.10
    tray_y = cy + s * 0.22
    tx1 = cx - tray_w / 2
    ty1 = tray_y - tray_h / 2
    tx2 = cx + tray_w / 2
    ty2 = tray_y + tray_h / 2
    draw.ellipse([tx1, ty1, tx2, ty2], fill=TRAY_COLOR)
    # borda superior da bandeja (brilho)
    draw.arc([tx1, ty1, tx2, ty2], start=200, end=340,
             fill=GOLD_COLOR, width=max(1, round(s * 0.025)))

    # ── Prato (elipse) ───────────────────────────────────────────────────────
    plate_w = s * 0.60
    plate_h = s * 0.10
    plate_y = tray_y - tray_h * 0.5
    px1 = cx - plate_w / 2
    py1 = plate_y - plate_h / 2
    px2 = cx + plate_w / 2
    py2 = plate_y + plate_h / 2
    draw.ellipse([px1, py1, px2, py2], fill=PLATE_COLOR)

    # ── Cloche (domo semicircular) ───────────────────────────────────────────
    dome_w = s * 0.52
    dome_h = s * 0.36
    dome_y_base = plate_y + plate_h * 0.3          # base do domo coincide c/ prato
    dome_x1 = cx - dome_w / 2
    dome_y1 = dome_y_base - dome_h
    dome_x2 = cx + dome_w / 2
    dome_y2 = dome_y_base

    # corpo do domo
    draw.pieslice([dome_x1, dome_y1 * 0.98, dome_x2, dome_y2 + dome_h * 0.05],
                  start=180, end=360, fill=DOME_COLOR)
    # linha de base do domo sobre o prato
    draw.line([(dome_x1, dome_y_base), (dome_x2, dome_y_base)],
              fill=PLATE_COLOR, width=max(1, round(s * 0.015)))

    # reflexo diagonal no domo
    shine_x1 = cx - dome_w * 0.18
    shine_y1 = dome_y1 + dome_h * 0.08
    shine_x2 = cx - dome_w * 0.38
    shine_y2 = dome_y1 + dome_h * 0.35
    draw.line([(shine_x1, shine_y1), (shine_x2, shine_y2)],
              fill=DOME_SHINE, width=max(1, round(s * 0.025)))

    # ── Cabo/alça do domo ────────────────────────────────────────────────────
    handle_r = s * 0.045
    handle_cx = cx
    handle_cy = dome_y1 + handle_r * 0.6
    draw.ellipse([
        handle_cx - handle_r, handle_cy - handle_r,
        handle_cx + handle_r, handle_cy + handle_r
    ], fill=HANDLE_COLOR, outline=GOLD_COLOR, width=max(1, round(s * 0.015)))

    return img


def main():
    sizes = [256, 128, 64, 48, 32, 16]
    frames = [draw_icon(sz) for sz in sizes]

    output_path = "assets/app_garcom.ico"
    import os
    os.makedirs("assets", exist_ok=True)

    frames[0].save(
        output_path,
        format="ICO",
        sizes=[(sz, sz) for sz in sizes],
        append_images=frames[1:],
    )
    print(f"Ícone salvo em: {output_path}")
    print(f"Tamanhos incluídos: {sizes}")


if __name__ == "__main__":
    main()
