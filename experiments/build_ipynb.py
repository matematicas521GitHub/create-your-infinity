"""Construye el notebook final .ipynb a partir de fractals_core.py y
fractals_ui.py (mismo codigo que se probó), con celdas markdown."""
import nbformat as nbf

CORE = open("/home/z/my-project/scripts/fractals_core.py", encoding="utf-8").read()
UI = open("/home/z/my-project/scripts/fractals_ui.py", encoding="utf-8").read()

# ---- partir core por marcadores ----
m1 = "# ===== [CELDA: densidad] ====="
m2 = "# ===== [CELDA: meta] ====="
cell_paletas_kernels = CORE.split(m1)[0].rstrip()
cell_densidad = (m1 + CORE.split(m1)[1].split(m2)[0]).rstrip()
cell_meta = (m2 + CORE.split(m2)[1]).rstrip()

# ---- limpiar UI (bloque IMPORT_LOCAL y banner) ----
ui_lines = UI.splitlines()
out, saltando = [], False
for ln in ui_lines:
    if ln.startswith("# IMPORT_LOCAL_BEGIN"):
        saltando = True
        continue
    if ln.startswith("# IMPORT_LOCAL_END"):
        saltando = False
        continue
    if not saltando and ln.strip() != "# ===== [CELDA: ui] =====":
        out.append(ln)
cell_ui = "\n".join(out).strip()

MD1 = """# 🌌 CREATE YOUR INFINITY 3.0 | Math Fest

**Versión ampliada para Google Colab — 19 fractales interactivos.** Continuación natural del juego original *Create Your Infinity 2.0*: conservamos las 5 paletas de color y la estética, y añadimos 12 fractales nuevos, presets famosos, exportación de GIF, galería de una clic, modo cine y un motor NumPy vectorizado optimizado por orden de complejidad computacional.

## 🗂 Inventario de fractales (19)

| Nivel de complejidad | Fractales | Coste computacional |
|---|---|---|
| **1 · Escape rápido** | Mandelbrot, Julia, Burning Ship, Tricorn, Multibrot (z^d+c), Celtic, Buffalo | O(W·H·k̄) con *early-exit* (el bucle corta al escapar el último punto) |
| **2 · Raíces y racionales** | Phoenix, Nova, Magnet 1, Newton, Halley | O(W·H·k) — convergen o escapan; sin indexado *fancy* |
| **3 · Caos y densidad** | Lyapunov (λ), Clifford, De Jong, Tinkerbell, Popcorn, Helecho de Barnsley, Sierpinski | O(W·H·n) u O(K·m) sin *early-exit*; histograma con `np.bincount` |

**Fórmulas nuevas integradas** (verificadas contra las referencias clásicas):

- **Nova** (Newton relajado): `z ← z − R·(z³−1)/(3z²) + c`, con `z₀ = 1` y color por velocidad de convergencia.
- **Magnet 1** (percolación magnética): `z ← ((z²+c−1)/(2z+c−2))²`, con `z₀ = 0`; converge al imán `z=1` o escapa.
- **Phoenix** (tipo Julia): `z ← z² + c + p·z_{n−1}`, con el clásico `c = 0.5667, p = −0.5`.
- **Celtic**: `z ← |Re(z²)| + i·Im(z²) + c` · **Buffalo**: `z ← |Re(z²)| + i·|Im(z²)| + c`.
- **Lyapunov**: exponente `λ` de `z ← r·z(1−z)` con `r` alternando según una cadena (ej. `AB`) — lo estable oscurece, el caos ilumina.
- **Clifford / De Jong / Tinkerbell / Popcorn**: atractores extraños renderizados por densidad de órbita (escala logarítmica).
- **Barnsley / Sierpinski**: juego del caos con IFS.

## 🕹 Guía rápida del explorador

1. Ejecuta las celdas en orden. La **celda 3** crea el explorador.
2. Elige fractal, paleta e iteraciones en el panel izquierdo; los parámetros propios de cada fractal aparecen solos.
3. **Zoom con el ratón sobre la imagen**: `clic` = acercar ×2 · `shift+clic` = alejar ×2 · `alt+clic` = solo centrar. También hay botones (＋, −, pan, reset).
4. **Iteraciones adaptativas**: con "Auto-config" activado, al hacer zoom profundo las iteraciones suben solas (+30 por cada doble de zoom).
5. **Presets famosos**: el dropdown "Presets" salta a caballitos de mar, espiral de Misiurewicz, Conejo de Douady, la nave del Burning Ship, el Zera de Lyapunov y más (42 presets en total).
6. **Guardar PNG** descarga la imagen al disco de Colab; **Exportar GIF** anima un zoom de 24 fotogramas (~7 s); **Modo cine** hace un zoom automático en vivo (18 pasos, ~15 s) y luego restaura la vista; **Galería 1 clic** renderiza los 19 fractales en una sola lámina (~10 s).

## ⚙️ Optimización por complejidad computacional

- Los kernels de escape iteran **todo el plano a la vez** con `np.where` (los puntos escapados se congelan) — evitan el indexado *fancy*, que copia memoria y penaliza 2-3× en NumPy.
- **Early-exit**: el bucle se detiene apenas el último píxel activo escapa; en vistas exteriores el coste real cae muy por debajo de O(W·H·k_max).
- Color suavizado `μ = k + 1 − log(log|z|/log R)/log p` y **normalización adaptativa por percentiles**, para que cada vista aproveche toda la paleta.
- Los mapas de densidad acumulan millones de impactos con `np.bincount` (O(N) por paso) y auto-encuadran el atractor descartando órbitas divergentes.
- La tabla `META` centraliza vista, iteraciones y coste de cada fractal; el visor estima y muestra el tiempo de render."""

MD2 = """## 💡 Consejos finales

- **Zoom profundo**: deja "Auto-config" activado; si aparecen manchas planas, sube iteraciones (límite 1000). La precisión de `float64` permite zooms de hasta ~×100 000 sin pixelar.
- **Tiempos aproximados en Colab (CPU, 800×560)**: nivel 1 ≈ 0.2–0.5 s · nivel 2 ≈ 0.5–1.5 s · nivel 3 ≈ 0.3–2.5 s. El GIF tarda ~7 s, el cine ~15 s y la galería ~10 s.
- **Descargar archivos**: el botón PNG/GIF guarda en `/content`; para bajarlo a tu equipo añade
  `from google.colab import files; files.download(nombre)`.
- **Paletas**: 8 disponibles (las 5 originales + Aurora, Dulce y Ámbar); con "Invertir paleta" los interiores brillan y los exteriores se oscurecen.
- **Explora parámetros**: en Julia mueve `c` con dos dedos de precisión (0.001); en Phoenix, `p` negativo da alas; en Lyapunov prueba cadenas `AAB`, `ABBB` o `AAAAABBBB`; en los atractores, cualquier valor de a,b,c,d en (−3, 3) que no diverja crea un new-estrellado.
- **Créditos**: Math Fest · sucesor de *Create Your Infinity 2.0* · fórmulas verificadas con Wikipedia (Newton/Nova), Ultra Fractal (Phoenix Julia), Fractint/Paul Bourke (Magnet) y fractalfoundation.org (Celtic)."""


def code_cell(src):
    return nbf.v4.new_code_cell(src.strip("\n"))


nb = nbf.v4.new_notebook()
nb.cells = [
    nbf.v4.new_markdown_cell(MD1),
    code_cell("""# Instalación de dependencias (numpy y matplotlib ya vienen en Colab)
!pip install -q ipywidgets ipyevents pillow"""),
    code_cell(cell_paletas_kernels),
    code_cell(cell_densidad),
    code_cell(cell_meta),
    code_cell(cell_ui),
    code_cell("""# Ejecutar el explorador interactivo (19 fractales, presets, GIF, cine y galería)
explorer = FractalExplorer()
explorer.display()

# Galería de una clic con los 19 fractales (también hay botón en el panel):
# galeria()"""),
    nbf.v4.new_markdown_cell(MD2),
]
nb.metadata = {
    "colab": {"name": "CREATE YOUR INFINITY 3.0 - Math Fest.ipynb",
              "provenance": [], "collapsed_sections": []},
    "kernelspec": {"name": "python3", "display_name": "Python 3"},
    "language_info": {"name": "python"},
}

nbf.validate(nb)
DEST = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/notebooks/CREATE_YOUR_INFINITY_3.0_MathFest.ipynb"
import os
os.makedirs(os.path.dirname(DEST), exist_ok=True)
nbf.write(nb, DEST)
print("notebook escrito:", DEST)
print("celdas:", len(nb.cells), "| tipos:", [c.cell_type for c in nb.cells])
