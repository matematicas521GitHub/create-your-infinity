# ===== [CELDA: ui] =====
# ------------------------------------------------------------
# 7. Explorador interactivo (ipywidgets + ipyevents)
#    - clic izq: zoom x2 centrado | shift+clic: alejar x2
#    - alt+clic: solo centrar | botones: pan, GIF, cine, galeria
# ------------------------------------------------------------
import io, time, math
import ipywidgets as widgets
from IPython.display import display, Image as IPImage, clear_output
try:
    from ipyevents import Event
    HAY_EVENTOS = True
except Exception:
    HAY_EVENTOS = False
from PIL import Image as PILImage

# IMPORT_LOCAL_BEGIN
if "generar_fractal" not in dir():
    from fractals_core import *  # noqa (solo pruebas locales)
# IMPORT_LOCAL_END

RES_OPCIONES = [("Rapida  480 x 336", (480, 336)),
                ("Media  800 x 560", (800, 560)),
                ("Alta  1100 x 770", (1100, 770))]


def _rgb_a_bytes(rgb, flip=True):
    """RGB float -> bytes PNG (volteado para que Y apunte hacia arriba)."""
    a = np.flipud(rgb) if flip else rgb
    a = (np.clip(a, 0.0, 1.0) * 255).astype(np.uint8)
    buf = io.BytesIO()
    PILImage.fromarray(a).save(buf, format="PNG")
    return buf.getvalue()


class FractalExplorer:
    def __init__(self):
        self.tipo = "Mandelbrot"
        m = META[self.tipo]
        self.center = tuple(m["view"][:2])
        self.scale = m["view"][2]
        self.iter = m["iter"]
        self.res = (800, 560)
        self.xlim = self.ylim = None
        self._factor = 1.0
        self._cine = False

        # ---------- widgets de seleccion ----------
        orden = sorted(META, key=lambda t: (META[t]["grupo"], t))
        self.tipo_w = widgets.Dropdown(
            options=[(t, t) for t in orden],
            value=self.tipo, description="Fractal:",
            style=dict(description_width="80px"), layout=widgets.Layout(width="300px"))
        self.preset_w = widgets.Dropdown(
            options=[("-- elegir preset --", None)], value=None,
            description="Presets:", style=dict(description_width="80px"),
            layout=widgets.Layout(width="300px"))
        self.palette_w = widgets.Dropdown(
            options=[(n, i) for i, n in enumerate(NOMBRES_PALETAS)], value=0,
            description="Paleta:", style=dict(description_width="80px"),
            layout=widgets.Layout(width="300px"))
        self.invert_w = widgets.Checkbox(value=False, description="Invertir paleta",
                                         indent=False)
        self.auto_w = widgets.Checkbox(value=True, indent=False,
                                       description="Auto-config al cambiar de fractal")
        self.iter_w = widgets.IntSlider(value=self.iter, min=30, max=1000, step=10,
                                        description="Iteraciones:", continuous_update=False,
                                        style=dict(description_width="80px"),
                                        layout=widgets.Layout(width="300px"))
        self.res_w = widgets.Dropdown(options=RES_OPCIONES, value=(800, 560),
                                      description="Resolucion:", style=dict(description_width="80px"),
                                      layout=widgets.Layout(width="300px"))
        self._cambios_bloqueados = False

        # ---------- widgets de parametros ----------
        sw = dict(continuous_update=False, style=dict(description_width="80px"),
                  layout=widgets.Layout(width="300px"))
        self.c_real_w = widgets.FloatSlider(value=-0.4, min=-2, max=2, step=0.001,
                                            description="c real:", **sw)
        self.c_imag_w = widgets.FloatSlider(value=0.6, min=-2, max=2, step=0.001,
                                            description="c imag:", **sw)
        self.d_w = widgets.IntSlider(value=3, min=2, max=10, step=1,
                                     description="grado d:", **sw)
        self.p_w = widgets.FloatSlider(value=-0.5, min=-1, max=1, step=0.01,
                                       description="p (fénix):", **sw)
        self.R_w = widgets.FloatSlider(value=1.0, min=0.3, max=2.5, step=0.05,
                                       description="R (nova):", **sw)
        self.h_w = widgets.FloatSlider(value=1.0, min=0.2, max=2.0, step=0.05,
                                       description="h (popcorn):", **sw)
        self.seq_w = widgets.Text(value="AB", description="Cadena:",
                                  style=dict(description_width="80px"),
                                  layout=widgets.Layout(width="300px"))
        self.a_w = widgets.FloatSlider(value=-1.4, min=-3, max=3, step=0.01,
                                       description="a:", **sw)
        self.b_w = widgets.FloatSlider(value=1.6, min=-3, max=3, step=0.01,
                                       description="b:", **sw)
        self.abc_c_w = widgets.FloatSlider(value=1.0, min=-3, max=3, step=0.01,
                                           description="c (atractor):", **sw)
        self.d_abc_w = widgets.FloatSlider(value=0.7, min=-3, max=3, step=0.01,
                                           description="d (atractor):", **sw)
        self._todos_param = [self.c_real_w, self.c_imag_w, self.d_w, self.p_w,
                             self.R_w, self.h_w, self.seq_w, self.a_w, self.b_w,
                             self.abc_c_w, self.d_abc_w]

        # ---------- botones ----------
        self.btn_zoom_in = widgets.Button(description="Zoom +", tooltip="Acercar x2",
                                          button_style="primary")
        self.btn_zoom_out = widgets.Button(description="Zoom −", tooltip="Alejar x2")
        self.btn_reset = widgets.Button(description="Reset vista", tooltip="Vista por defecto")
        self.btn_up = widgets.Button(description="↑", layout=widgets.Layout(width="42px"))
        self.btn_down = widgets.Button(description="↓", layout=widgets.Layout(width="42px"))
        self.btn_left = widgets.Button(description="←", layout=widgets.Layout(width="42px"))
        self.btn_right = widgets.Button(description="→", layout=widgets.Layout(width="42px"))
        self.btn_png = widgets.Button(description="Guardar PNG", button_style="success")
        self.btn_gif = widgets.Button(description="Exportar GIF", button_style="warning")
        self.btn_cine = widgets.Button(description="Modo cine", button_style="info")
        self.btn_galeria = widgets.Button(description="Galería 1 clic", button_style="danger")

        self.titulo = widgets.HTML()
        self.status = widgets.HTML()
        self.hint = widgets.HTML(
            value="<span style='color:#8899aa;font-size:11px'>"
                  "🖱️ clic = zoom x2 &nbsp;|&nbsp; shift+clic = alejar &nbsp;|&nbsp; "
                  "alt+clic = centrar</span>")
        self.imagen = widgets.Image(format="png", value=b"")
        self.out = widgets.Output()

        # ---------- observadores ----------
        self.tipo_w.observe(self._on_tipo, names="value")
        self.preset_w.observe(self._on_preset, names="value")
        for w in (self.palette_w, self.invert_w, self.iter_w, self.res_w,
                  self.c_real_w, self.c_imag_w, self.d_w, self.p_w, self.R_w,
                  self.h_w, self.seq_w, self.a_w, self.b_w, self.abc_c_w, self.d_abc_w):
            w.observe(self._obs_param, names="value")

        self.btn_zoom_in.on_click(lambda b: self._zoom(0.5))
        self.btn_zoom_out.on_click(lambda b: self._zoom(2.0))
        self.btn_reset.on_click(self._on_reset)
        self.btn_up.on_click(lambda b: self._pan(0, 0.25))
        self.btn_down.on_click(lambda b: self._pan(0, -0.25))
        self.btn_left.on_click(lambda b: self._pan(-0.25, 0))
        self.btn_right.on_click(lambda b: self._pan(0.25, 0))
        self.btn_png.on_click(self._on_png)
        self.btn_gif.on_click(self._on_gif)
        self.btn_cine.on_click(self._on_cine)
        self.btn_galeria.on_click(self._on_galeria)

        if HAY_EVENTOS:
            self.eventos = Event(source=self.imagen, watched_events=["click"])
            self.eventos.on_msg(self._on_click)

        self._actualizar_presets()
        self._actualizar_visibilidad()
        self._render()

    # ---------------- interfaz ----------------
    def display(self):
        filas1 = widgets.VBox([self.tipo_w, self.preset_w, self.palette_w,
                               self.invert_w, self.auto_w, self.iter_w, self.res_w])
        filas2 = widgets.VBox([self.c_real_w, self.c_imag_w, self.d_w, self.p_w,
                               self.R_w, self.h_w, self.seq_w,
                               self.a_w, self.b_w, self.abc_c_w, self.d_abc_w])
        nav = widgets.HBox([self.btn_zoom_in, self.btn_zoom_out, self.btn_reset,
                            self.btn_left, self.btn_up, self.btn_down, self.btn_right])
        acciones = widgets.HBox([self.btn_png, self.btn_gif, self.btn_cine, self.btn_galeria])
        controles = widgets.VBox([filas1, filas2, nav, acciones],
                                 layout=widgets.Layout(width="330px"))
        visor = widgets.VBox([self.titulo, self.imagen, self.hint, self.status, self.out])
        display(widgets.HBox([controles, visor],
                             layout=widgets.Layout(flex="wrap")))

    # ---------------- helpers de vista ----------------
    def _obs_param(self, ch):
        if not self._cambios_bloqueados:
            self._render()

    def _dims(self):
        m = META[self.tipo]
        W, H = self.res_w.value
        if m.get("portrait"):
            W, H = H, W
        return W, H

    def _zoom(self, factor):
        if not META[self.tipo].get("zoomable", True):
            return
        self.scale *= factor
        base = META[self.tipo]["view"][2]
        techo = base * (1.0 if META[self.tipo].get("exact_view") else 1.3)
        self.scale = float(np.clip(self.scale, base * 3e-5, techo))
        if self.auto_w.value:                      # iteraciones adaptativas al zoom
            prof = max(0.0, math.log2(base / self.scale))
            self.iter_w.value = int(min(1000, META[self.tipo]["iter"] + 30 * prof))
        self._render()

    def _pan(self, fx, fy):
        self.center = (self.center[0] + fx * self.scale,
                       self.center[1] + fy * self.scale)
        self._render()

    def _on_reset(self, b=None):
        m = META[self.tipo]
        self.center = tuple(m["view"][:2])
        self.scale = m["view"][2]
        self.iter_w.value = m["iter"]
        self._render()

    # ---------------- handlers ----------------
    def _on_tipo(self, ch):
        self.tipo = ch["new"]
        self._cambios_bloqueados = True
        try:
            if self.auto_w.value:
                m = META[self.tipo]
                self.center = tuple(m["view"][:2])
                self.scale = m["view"][2]
                self.iter_w.value = m["iter"]
                self._cargar_param_defecto()
        finally:
            self._cambios_bloqueados = False
        self._actualizar_presets()
        self._actualizar_visibilidad()
        self._render()

    def _cargar_param_defecto(self):
        m = META[self.tipo]
        c = m.get("c", (-0.4, 0.6))
        self.c_real_w.value, self.c_imag_w.value = c
        self.d_w.value = 3
        self.p_w.value = -0.5
        self.R_w.value = 1.0
        self.h_w.value = 1.0
        a, b, cc, dd = m.get("abc", (-1.4, 1.6, 1.0, 0.7))
        self.a_w.value, self.b_w.value = a, b
        self.abc_c_w.value, self.d_abc_w.value = cc, dd
        self.seq_w.value = "AB"

    def _actualizar_presets(self):
        ops = [("-- elegir preset --", None)]
        ops += [(n, i) for i, (n, _) in enumerate(PRESETS.get(self.tipo, []))]
        self.preset_w.options = ops
        self.preset_w.value = None

    def _on_preset(self, ch):
        if ch["new"] is None:
            return
        nombre, aj = PRESETS[self.tipo][ch["new"]]
        self._cambios_bloqueados = True
        try:
            if "center" in aj or "scale" in aj:
                cx, cy = aj.get("center", META[self.tipo]["view"][:2])
                self.center = (cx, cy)
                self.scale = aj.get("scale", META[self.tipo]["view"][2])
            if "iter" in aj:
                self.iter_w.value = aj["iter"]
            if "c" in aj:
                self.c_real_w.value, self.c_imag_w.value = aj["c"]
            if "d" in aj:
                self.d_w.value = aj["d"]
            if "p" in aj:
                self.p_w.value = aj["p"]
            if "R_nova" in aj:
                self.R_w.value = aj["R_nova"]
            if "h_pop" in aj:
                self.h_w.value = aj["h_pop"]
            if "seq" in aj:
                self.seq_w.value = aj["seq"]
            if "abc" in aj:
                a, b, cc, dd = aj["abc"]
                self.a_w.value, self.b_w.value = a, b
                self.abc_c_w.value, self.d_abc_w.value = cc, dd
        finally:
            self._cambios_bloqueados = False
        self._render()

    def _actualizar_visibilidad(self):
        activos = META[self.tipo]["params"]
        pares = {"c": (self.c_real_w, self.c_imag_w), "d": (self.d_w,),
                 "p": (self.p_w,), "R": (self.R_w,), "h": (self.h_w,),
                 "seq": (self.seq_w,), "abc": (self.a_w, self.b_w,
                                                self.abc_c_w, self.d_abc_w)}
        for w in self._todos_param:
            w.layout.display = "none"
        for clave in activos:
            for w in pares.get(clave, ()):
                w.layout.display = ""

    def _on_click(self, event):
        if self._cine:
            return
        alt = event.get("altKey", False)
        shift = event.get("shiftKey", False)
        if not META[self.tipo].get("zoomable", True):
            return
        px = event.get("offsetX", None)
        py = event.get("offsetY", None)
        if px is None:
            return
        W, H = self._dims()
        px *= self._factor
        py *= self._factor
        x0, x1 = self.xlim
        y1, y0 = self.ylim[1], self.ylim[0]
        dx = x0 + (x1 - x0) * px / W
        dy = y1 - (y1 - y0) * py / H       # imagen volteada: Y sube hacia arriba
        self.center = (dx, dy)
        if alt:                             # solo centrar
            self._render()
        else:
            self._zoom(0.5 if not shift else 2.0)

    # ---------------- acciones ----------------
    def _on_png(self, b=None):
        nombre = f"infinito_{self.tipo.replace(' ', '_')}_{int(time.time())}.png"
        PILImage.open(io.BytesIO(self.imagen.value)).save(nombre)
        with self.out:
            clear_output(wait=True)
            print(f"✔ PNG guardado: {nombre}")
            print("# en Colab:  from google.colab import files; files.download('" + nombre + "')")

    def _frames_actuales(self):
        m = META[self.tipo]
        return (dict(tipo=self.tipo, center=self.center, scale=self.scale,
                     iter=self.iter_w.value, res=self.res_w.value,
                     c=(self.c_real_w.value, self.c_imag_w.value), d=self.d_w.value,
                     p=self.p_w.value, R_nova=self.R_w.value, h_pop=self.h_w.value,
                     seq=self.seq_w.value or "AB",
                     abc=(self.a_w.value, self.b_w.value, self.abc_c_w.value, self.d_abc_w.value),
                     palette_idx=self.palette_w.value, invert=self.invert_w.value))

    @staticmethod
    def _render_frame(cfg, W, H):
        m = META[cfg["tipo"]]
        if m.get("portrait"):
            W, H = H, W
        cx, cy = cfg["center"]
        s = cfg["scale"]
        xlim = (cx - s / 2, cx + s / 2)
        ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
        rgb, xl, yl = generar_fractal(
            cfg["tipo"], W=W, H=H, xlim=xlim, ylim=ylim, max_iter=cfg["iter"],
            palette_idx=cfg["palette_idx"], invert=cfg["invert"], c=cfg["c"],
            d=cfg["d"], p=cfg["p"], abc=cfg["abc"], h_pop=cfg["h_pop"],
            seq=cfg["seq"], R_nova=cfg["R_nova"])
        return rgb, xl, yl

    def _on_gif(self, b=None):
        cfg = self._frames_actuales()
        W, H = 480, 336
        n = 24
        s0, s1 = cfg["scale"], cfg["scale"] * 0.02
        base = META[cfg["tipo"]]["view"][2]
        factores = np.geomspace(1.0, s1 / s0, n)
        frames = []
        t0 = time.time()
        with self.out:
            clear_output(wait=True)
            print("🎞 Renderizando GIF", end="")
        for i, f in enumerate(factores):
            cfg_i = dict(cfg)
            cfg_i["scale"] = s0 * f
            prof = max(0.0, math.log2(base / cfg_i["scale"]))
            cfg_i["iter"] = int(min(1000, max(60, cfg["iter"] + 30 * prof)))
            rgb, _, _ = self._render_frame(cfg_i, W, H)
            frames.append(PILImage.fromarray(
                (np.clip(rgb, 0, 1) * 255).astype(np.uint8)))
            with self.out:
                print(f" · {i + 1}/{n}", end="")
        nombre = f"infinito_{cfg['tipo'].replace(' ', '_')}_{int(time.time())}.gif"
        frames[0].save(nombre, save_all=True, append_images=frames[1:],
                       duration=120, loop=0)
        with self.out:
            clear_output(wait=True)
            print(f"✔ GIF guardado: {nombre}  ({time.time() - t0:.1f} s, {n} frames)")
            display(IPImage(filename=nombre))
            print("# en Colab:  from google.colab import files; files.download('" + nombre + "')")

    def _on_cine(self, b=None):
        """Zoom automatico progresivo en vivo (18 pasos), luego restaura."""
        guardado = self._frames_actuales()
        self._cine = True
        self._cambios_bloqueados = True
        try:
            base = META[self.tipo]["view"][2]
            for i in range(18):
                self.scale /= 1.18
                prof = max(0.0, math.log2(base / self.scale))
                self.iter_w.value = int(min(1000, META[self.tipo]["iter"] + 30 * prof))
                self._render()
            with self.out:
                clear_output(wait=True)
                print("🎬 Modo cine terminado: vista restaurada.")
        finally:
            self._cine = False
            self._cambios_bloqueados = False
            self.center = guardado["center"]
            self.scale = guardado["scale"]
            self.iter_w.value = guardado["iter"]
            self._render()

    def _on_galeria(self, b=None):
        with self.out:
            clear_output(wait=True)
            print("🖼 Generando galería de los 19 fractales...")
            ruta = galeria()

    # ---------------- render ----------------
    def _render(self):
        cfg = self._frames_actuales()
        W, H = self._dims()
        t0 = time.time()
        rgb, xl, yl = self._render_frame(cfg, W, H)
        dt = time.time() - t0
        self.xlim, self.ylim = xl, yl
        self.imagen.value = _rgb_a_bytes(rgb, flip=True)
        disp_w = min(W, 700)
        disp_h = int(H * disp_w / W)
        self._factor = W / disp_w
        self.imagen.layout = widgets.Layout(width=f"{disp_w}px", height=f"{disp_h}px")
        m = META[self.tipo]
        cx, cy = self.center
        self.titulo.value = (
            f"<div style='font-size:16px'><b>🌟 {self.tipo}</b> "
            f"<span style='color:#8899aa'>· {m['formula']} · coste {m['costo']}</span></div>")
        self.status.value = (
            f"<span style='color:#8899aa;font-size:12px'>⏱ {dt:.2f} s · {W}x{H} · "
            f"iter {cfg['iter']} · zoom ×{META[self.tipo]['view'][2] / self.scale:.1f} · "
            f"centro ({cx:.4g}, {cy:.4g}) · paleta {NOMBRES_PALETAS[cfg['palette_idx']]}"
            f"{' (inv)' if cfg['invert'] else ''}</span>")


# ------------------------------------------------------------
# 8. Galeria de una clic: los 19 fractales con sus vistas default
# ------------------------------------------------------------
def galeria(W_tile=400, H_tile=280, paleta=0, guardar=True):
    tipos = list(META)
    cols, filas = 5, 4
    fig, axes = plt.subplots(filas, cols, figsize=(cols * 3.2, filas * 2.4),
                             facecolor="#0d1222")
    t0 = time.time()
    for ax, tipo in zip(axes.flat, tipos):
        rgb, _, _ = generar_fractal(tipo, W=W_tile, H=H_tile, palette_idx=paleta)
        ax.imshow(rgb, origin="lower")
        ax.set_title(tipo, color="w", fontsize=10)
        ax.axis("off")
    for ax in axes.flat[len(tipos):]:
        ax.axis("off")
    fig.suptitle("CREATE YOUR INFINITY 3.0 · Math Fest · 19 fractales",
                 color="w", fontsize=15)
    ruta = "galeria_create_your_infinity_3.png"
    if guardar:
        fig.savefig(ruta, dpi=100, facecolor="#0d1222", bbox_inches="tight")
    plt.show()
    print(f"🖼 {len(tipos)} fractales en {time.time() - t0:.1f} s" +
          (f" · guardados en {ruta}" if guardar else ""))
    return ruta
