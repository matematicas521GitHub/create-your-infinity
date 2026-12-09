"""Construye el notebook 3.3 (.ipynb) y el monolítico .py a partir de
f33_core.py, f33_ui.py y f33_galeria.py (mismo código probado)."""
import nbformat as nbf

CORE = open("/home/z/my-project/scripts/f33_core.py", encoding="utf-8").read()
UI = open("/home/z/my-project/scripts/f33_ui.py", encoding="utf-8").read()
GAL = open("/home/z/my-project/scripts/f33_galeria.py", encoding="utf-8").read()


def limpiar(src):
    """Quita banner de celda y el bloque IMPORT_LOCAL (solo pruebas)."""
    out, saltando = [], False
    for ln in src.splitlines():
        if ln.startswith("# IMPORT_LOCAL_BEGIN"):
            saltando = True
            continue
        if ln.startswith("# IMPORT_LOCAL_END"):
            saltando = False
            continue
        if not saltando and not ln.startswith("# ===== [CELDA"):
            out.append(ln)
    return "\n".join(out).strip("\n")


cell_nucleo = CORE.strip("\n")
cell_ui = limpiar(UI)
cell_galeria = limpiar(GAL)

PIPD = "# --- Celda 1: Instalación de dependencias ---\n!pip install -q ipywidgets ipyevents pillow"
EJEC = "# --- Celda 5: Ejecutar ---\nexplorer = FractalExplorer()\nexplorer.display()\n\n# Galería global de los 19 fractales (también hay botón en el panel):\n# galeria()"

MD1 = """# 🌌 CREATE YOUR INFINITY 3.3 | Math Fest Edition — motor optimizado

Versión **3.2 → 3.3**: mismas funciones (19 fractales, 42 presets, paletas científicas, GIF, cine, galería, descargas automáticas) con el **orden de complejidad computacional mejorado** y un bug de la galería corregido.

## ⚡ Qué cambió en el motor (medido a 800×560, CPU Colab)

| Optimización | Antes (3.2) | Ahora (3.3) |
|---|---|---|
| **Conjunto activo compactado**: los kernels iterativos ya no recalculan todo el plano en cada paso; los puntos que escapan o convergen salen de los arrays de trabajo y el bucle termina cuando el conjunto se vacía. Coste `O(Σₖ |Aₖ|)` en vez de `O(W·H·k_max)`. | plano completo siempre | solo supervivientes |
| **Arranque templado (warm start)**: el auto-encuadre entrega su nube de órbitas ya asentadas sobre el atractor; se eliminan iteraciones de transitorio y bastan 150k órbitas productivas para la densidad que antes daban 180k. | 180k órbitas frías | 150k órbitas en el atractor |
| **Lyapunov en float32**: mitad de memoria y ancho de banda (el bucle `O((skip+n)·H·W)` es inherente al fractal). | float64 | float32 |
| **API de colormaps moderna** (`matplotlib.colormaps`, sin deprecaciones) y **bug de galería corregido**: el `clear_output` de la 3.2 borraba la figura ya renderizada. | figura borrada | barra fuera, figura visible |

### Benchmark medido (segundos, mínimo de 2 ejecuciones)

| Fractal | 3.2 | 3.3 | Aceleración |
|---|---|---|---|
| Tricorn | 0.63 | 0.10 | **×6.6** |
| Julia | 0.66 | 0.11 | **×6.0** |
| Phoenix | 1.01 | 0.20 | **×5.1** |
| Burning Ship | 0.87 | 0.19 | ×4.7 |
| Mandelbrot | 0.71 | 0.22 | ×3.3 |
| Celtic | 0.98 | 0.26 | ×3.8 |
| Newton | 0.76 | 0.24 | ×3.2 |
| Multibrot | 0.75 | 0.28 | ×2.7 |
| Buffalo | 0.95 | 0.36 | ×2.7 |
| Nova | 2.65 | 1.02 | ×2.6 |
| Magnet 1 | 2.48 | 1.07 | ×2.3 |
| Lyapunov | 1.71 | 0.93 | ×1.9 |
| Halley | 0.39 | 0.22 | ×1.7 |
| Tinkerbell | 1.17 | 0.84 | ×1.4 |
| De Jong | 2.50 | 2.19 | ×1.1 |
| Clifford | 2.20 | 2.01 | ×1.1 |
| Popcorn / Barnsley / Sierpinski | — | — | ×1.0 (sin escape posible) |
| **TOTAL (19 fractales)** | **22.3 s** | **12.2 s** | **×1.84** |

*Los kernels de densidad (Popcorn, IFS) no pueden acelerarse asintóticamente: sus órbitas no escapan ni convergen, así que cada paso visita el plano completo por diseño — ahí la 3.3 gana en calidad (warm start), no en tiempo.*

## 🕹 Guía rápida

1. Ejecuta las celdas en orden (la 1 instala `ipywidgets`/`ipyevents`; el resto ya vienen en Colab).
2. Elige fractal, paleta e iteraciones; los parámetros propios aparecen solos.
3. **Ratón sobre la imagen**: `clic` = zoom ×2 · `shift+clic` = alejar ×2 · `alt+clic` = solo centrar.
4. **Auto-config** sube las iteraciones solas al hacer zoom profundo (+30 por doble de zoom).
5. **Presets**: caballitos de mar, Misiurewicz, Conejo de Douady, la nave, el Zera de Lyapunov y 37 más.
6. **Guardar PNG** (descarga automática en Colab) · **Exportar GIF** (24 frames, ~6 s) · **Modo cine** (zoom en vivo, ~12 s) · **Galería** (19 fractales, ~7 s)."""

MD2 = """## 💡 Consejos

- **Zoom profundo**: hasta ~×100 000 con `float64`; si ves manchas planas, sube iteraciones (máx. 1000) o deja Auto-config activo.
- **Descargas**: en Colab los botones abren el diálogo de descarga; en Jupyter local los archivos quedan junto al notebook.
- **Paletas**: 8 colormaps científicos; "Invertir paleta" intercambia brillantes y oscuros.
- **Lyapunov**: prueba cadenas `AAB`, `ABBB`, `AAAAABBBB` — cada cadena es otro fractal.
- **Atractores**: cualquier combinación de a,b,c,d en (−3,3) que no diverja crea un nuevo dibujo; el encuadre es automático.
- **Complejidad por nivel**: Nivel 1 (escape, ~0.1–0.4 s) · Nivel 2 (raíces/racionales, ~0.2–1.1 s) · Nivel 3 (caos/densidad, ~0.3–2.2 s)."""


def code_cell(src):
    return nbf.v4.new_code_cell(src.strip("\n"))


nb = nbf.v4.new_notebook()
nb.cells = [
    nbf.v4.new_markdown_cell(MD1),
    code_cell(PIPD),
    code_cell(cell_nucleo),
    code_cell(cell_ui),
    code_cell(cell_galeria),
    code_cell(EJEC),
    nbf.v4.new_markdown_cell(MD2),
]
nb.metadata = {
    "colab": {"name": "CREATE YOUR INFINITY 3.3 - MathFest.ipynb",
              "provenance": [], "collapsed_sections": []},
    "kernelspec": {"name": "python3", "display_name": "Python 3"},
    "language_info": {"name": "python"},
}
nbf.validate(nb)

DEST_NB = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb"
nbf.write(nb, DEST_NB)
print("notebook:", DEST_NB, "| celdas:", len(nb.cells))

# ---- monolítico .py (mismo formato de celdas que el 3.2 del usuario) ----
DEST_PY = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/notebooks/create_your_infinity_3.3.py"
with open(DEST_PY, "w", encoding="utf-8") as f:
    f.write("""# ============================================================
#  CREATE YOUR INFINITY 3.3 | Math Fest Edition
#  Código fuente por celdas (idéntico al notebook .ipynb).
#  Motor optimizado: conjunto activo compactado (O(Σ|A_k|)),
#  warm start en atractores y Lyapunov en float32.
# ============================================================

""")
    f.write(PIPD + "\n\n")
    f.write("# --- Celda 2: Núcleo Matemático y Paletas (motor optimizado) ---\n")
    f.write(cell_nucleo + "\n\n")
    f.write("# --- Celda 3: Interfaz interactiva y Explorador ---\n")
    f.write(cell_ui + "\n\n")
    f.write("# --- Celda 4: Galería Global ---\n")
    f.write(cell_galeria + "\n\n")
    f.write(EJEC + "\n")
print("monolítico:", DEST_PY)
