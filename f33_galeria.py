# ===== [CELDA: galeria] =====
# --- Celda 4: Galería Global ---
# IMPORT_LOCAL_BEGIN
if "META" not in dir():
    import time  # noqa
    import ipywidgets as widgets  # noqa
    from IPython.display import display, clear_output  # noqa
    from f33_core import *  # noqa (solo pruebas locales)
    from f33_ui import _descargar  # noqa
# IMPORT_LOCAL_END

def galeria(W_tile=400, H_tile=280, paleta=0, descargar=True):
    """Lámina con los 19 fractales (vistas por defecto) + barra de progreso.
    Nota 3.3: el clear_output se hace ANTES de plt.show() para no borrar
    la figura ya renderizada (bug de la 3.2)."""
    tipos = list(META); cols, filas = 5, 4
    fig, axes = plt.subplots(filas, cols, figsize=(cols * 3.2, filas * 2.4), facecolor="#ffffff")
    t0 = time.time()

    prog = widgets.IntProgress(value=0, min=0, max=len(tipos), description='Galería:')
    display(prog)

    for i, (ax, tipo) in enumerate(zip(axes.flat, tipos)):
        rgb, _, _ = generar_fractal(tipo, W=W_tile, H=H_tile, palette_idx=paleta)
        ax.imshow(rgb, origin="lower"); ax.set_title(tipo, color="#2c3e50", fontsize=11, fontweight='bold'); ax.axis("off")
        prog.value = i + 1

    for ax in axes.flat[len(tipos):]: ax.axis("off")
    fig.suptitle("CREATE YOUR INFINITY 3.3 · Math Fest · motor optimizado", color="#2c3e50", fontsize=18, fontweight='bold')

    clear_output(wait=True)          # quita la barra sin tocar la figura
    ruta = "galeria_create_your_infinity_3.png"
    fig.savefig(ruta, dpi=150, facecolor="#ffffff", bbox_inches="tight")
    plt.show()
    print(f"🖼 {len(tipos)} fractales en {time.time() - t0:.1f} s · guardada en {ruta}")
    if descargar: _descargar(ruta)
    return ruta
