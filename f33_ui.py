# ===== [CELDA: ui] =====
# --- Celda 3: Interfaz interactiva y Explorador ---
import io, time, math
import ipywidgets as widgets
from IPython.display import display, Image as IPImage, clear_output
from PIL import Image as PILImage

# IMPORT_LOCAL_BEGIN
if "generar_fractal" not in dir():
    from f33_core import *  # noqa (solo pruebas locales)
# IMPORT_LOCAL_END

RES_OPCIONES = [("Rapida 480x336", (480, 336)), ("Media 800x560", (800, 560)), ("Alta 1100x770", (1100, 770))]

def _rgb_a_bytes(rgb, flip=True):
    a = np.flipud(rgb) if flip else rgb
    a = (np.clip(a, 0.0, 1.0) * 255).astype(np.uint8)
    buf = io.BytesIO()
    PILImage.fromarray(a).save(buf, format="PNG")
    return buf.getvalue()

def _descargar(nombre):
    try:
        from google.colab import files
        files.download(nombre)
    except Exception:
        pass

class FractalExplorer:
    def __init__(self):
        self.tipo = "Mandelbrot"
        m = META[self.tipo]
        self.center = tuple(m["view"][:2])
        self.scale = m["view"][2]
        self.xlim = self.ylim = None
        self._factor = 1.0
        self._cine = False

        # Widgets de seleccion
        orden = sorted(META, key=lambda t: (META[t]["grupo"], t))
        self.tipo_w = widgets.Dropdown(options=[(t, t) for t in orden], value=self.tipo, description="Fractal:", layout=widgets.Layout(width="280px"))
        self.preset_w = widgets.Dropdown(options=[("-- elegir preset --", None)], value=None, description="Presets:", layout=widgets.Layout(width="280px"))
        self.palette_w = widgets.Dropdown(options=[(n, i) for i, n in enumerate(NOMBRES_PALETAS)], value=0, description="Paleta:", layout=widgets.Layout(width="280px"))
        self.invert_w = widgets.Checkbox(value=False, description="Invertir paleta", indent=False)
        self.auto_w = widgets.Checkbox(value=True, indent=False, description="Auto-config al cambiar")
        self.iter_w = widgets.IntSlider(value=m["iter"], min=30, max=1000, step=10, description="Iteraciones:", continuous_update=False, layout=widgets.Layout(width="280px"))
        self.res_w = widgets.Dropdown(options=RES_OPCIONES, value=(800, 560), description="Resolucion:", layout=widgets.Layout(width="280px"))
        self._cambios_bloqueados = False

        # Parametros
        sw = dict(continuous_update=False, layout=widgets.Layout(width="280px"))
        self.c_real_w = widgets.FloatSlider(value=-0.4, min=-2, max=2, step=0.001, description="c real:", **sw)
        self.c_imag_w = widgets.FloatSlider(value=0.6, min=-2, max=2, step=0.001, description="c imag:", **sw)
        self.d_w = widgets.IntSlider(value=3, min=2, max=10, step=1, description="grado d:", **sw)
        self.p_w = widgets.FloatSlider(value=-0.5, min=-1, max=1, step=0.01, description="p (fenix):", **sw)
        self.R_w = widgets.FloatSlider(value=1.0, min=0.3, max=2.5, step=0.05, description="R (nova):", **sw)
        self.h_w = widgets.FloatSlider(value=1.0, min=0.2, max=2.0, step=0.05, description="h (popcorn):", **sw)
        self.seq_w = widgets.Text(value="AB", description="Cadena:", layout=widgets.Layout(width="280px"))
        self.a_w = widgets.FloatSlider(value=-1.4, min=-3, max=3, step=0.01, description="a:", **sw)
        self.b_w = widgets.FloatSlider(value=1.6, min=-3, max=3, step=0.01, description="b:", **sw)
        self.abc_c_w = widgets.FloatSlider(value=1.0, min=-3, max=3, step=0.01, description="c (atractor):", **sw)
        self.d_abc_w = widgets.FloatSlider(value=0.7, min=-3, max=3, step=0.01, description="d (atractor):", **sw)
        self._todos_param = [self.c_real_w, self.c_imag_w, self.d_w, self.p_w, self.R_w, self.h_w, self.seq_w, self.a_w, self.b_w, self.abc_c_w, self.d_abc_w]

        # Botones
        self.btn_zoom_in = widgets.Button(description="Zoom +", button_style="primary", layout=widgets.Layout(width="auto"))
        self.btn_zoom_out = widgets.Button(description="Zoom −", layout=widgets.Layout(width="auto"))
        self.btn_reset = widgets.Button(description="Reset", layout=widgets.Layout(width="auto"))
        self.btn_up = widgets.Button(description="↑", layout=widgets.Layout(width="40px"))
        self.btn_down = widgets.Button(description="↓", layout=widgets.Layout(width="40px"))
        self.btn_left = widgets.Button(description="←", layout=widgets.Layout(width="40px"))
        self.btn_right = widgets.Button(description="→", layout=widgets.Layout(width="40px"))
        self.btn_png = widgets.Button(description="Guardar PNG", button_style="success", layout=widgets.Layout(width="auto"))
        self.btn_gif = widgets.Button(description="Exportar GIF", button_style="warning", layout=widgets.Layout(width="auto"))
        self.btn_cine = widgets.Button(description="Modo cine", button_style="info", layout=widgets.Layout(width="auto"))
        self.btn_galeria = widgets.Button(description="Galería", button_style="danger", layout=widgets.Layout(width="auto"))

        # Estilos HTML para la feria
        self.header = widgets.HTML(
            "<h1 style='text-align:center; color:#2c3e50; font-family:Helvetica; margin-bottom:0;'>"
            "CREATE YOUR INFINITY 3.3</h1>"
            "<h3 style='text-align:center; color:#3498db; font-family:Helvetica; margin-top:0; margin-bottom:15px;'>"
            "Math Fest · Explorador de Fractales Científicos · motor optimizado</h3>"
        )
        self.titulo = widgets.HTML()
        self.status = widgets.HTML()
        self.hint = widgets.HTML(value="<span style='color:#7f8c8d;font-size:12px'>🖱️ clic = zoom x2 | shift+clic = alejar | alt+clic = centrar</span>")
        self.imagen = widgets.Image(format="png", value=b"")
        self.out = widgets.Output()

        # Observadores
        self.tipo_w.observe(self._on_tipo, names="value")
        self.preset_w.observe(self._on_preset, names="value")
        for w in (self.palette_w, self.invert_w, self.iter_w, self.res_w, *self._todos_param):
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

        try:
            from ipyevents import Event
            self.eventos = Event(source=self.imagen, watched_events=["click"])
            self.eventos.on_msg(self._on_click)
        except Exception:
            pass

        self._actualizar_presets()
        self._actualizar_visibilidad()
        self._render()

    def display(self):
        # Layout con estilo de panel de control
        f1 = widgets.VBox([self.tipo_w, self.preset_w, self.palette_w, self.invert_w, self.auto_w, self.iter_w, self.res_w])
        f2 = widgets.VBox(self._todos_param)
        nav1 = widgets.HBox([self.btn_zoom_in, self.btn_zoom_out, self.btn_reset])
        nav2 = widgets.HBox([self.btn_left, self.btn_up, self.btn_down, self.btn_right])
        acciones = widgets.HBox([self.btn_png, self.btn_gif, self.btn_cine, self.btn_galeria], layout=widgets.Layout(flex_flow="row wrap"))

        controles = widgets.VBox(
            [f1, f2, nav1, nav2, acciones],
            layout=widgets.Layout(width="310px", padding="15px", border="1px solid #bdc3c7", border_radius="10px", background_color="#f8f9fa")
        )
        visor = widgets.VBox([self.titulo, self.imagen, self.hint, self.status, self.out], layout=widgets.Layout(padding="10px"))

        display(self.header)
        display(widgets.HBox([controles, visor], layout=widgets.Layout(flex="wrap", align_items="flex-start")))

    def _obs_param(self, ch):
        if not self._cambios_bloqueados: self._render()

    def _dims(self):
        W, H = self.res_w.value
        if META[self.tipo].get("portrait"): W, H = H, W
        return W, H

    def _zoom(self, factor):
        if not META[self.tipo].get("zoomable", True): return
        self.scale *= factor
        base = META[self.tipo]["view"][2]
        techo = base * (1.0 if META[self.tipo].get("exact_view") else 1.3)
        self.scale = float(np.clip(self.scale, base * 3e-5, techo))
        if self.auto_w.value:
            prof = max(0.0, math.log2(base / self.scale))
            self.iter_w.value = int(min(1000, META[self.tipo]["iter"] + 30 * prof))
        self._render()

    def _pan(self, fx, fy):
        self.center = (self.center[0] + fx * self.scale, self.center[1] + fy * self.scale)
        self._render()

    def _on_reset(self, b=None):
        m = META[self.tipo]
        self.center = tuple(m["view"][:2])
        self.scale = m["view"][2]
        self.iter_w.value = m["iter"]
        self._render()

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
        self.d_w.value = 3; self.p_w.value = -0.5; self.R_w.value = 1.0; self.h_w.value = 1.0
        a, b, cc, dd = m.get("abc", (-1.4, 1.6, 1.0, 0.7))
        self.a_w.value, self.b_w.value = a, b
        self.abc_c_w.value, self.d_abc_w.value = cc, dd
        self.seq_w.value = "AB"

    def _actualizar_presets(self):
        ops = [("-- elegir preset --", None)] + [(n, i) for i, (n, _) in enumerate(PRESETS.get(self.tipo, []))]
        self.preset_w.options = ops
        self.preset_w.value = None

    def _on_preset(self, ch):
        if ch["new"] is None: return
        nombre, aj = PRESETS[self.tipo][ch["new"]]
        self._cambios_bloqueados = True
        try:
            if "center" in aj or "scale" in aj:
                cx, cy = aj.get("center", META[self.tipo]["view"][:2])
                self.center = (cx, cy)
                self.scale = aj.get("scale", META[self.tipo]["view"][2])
            if "iter" in aj: self.iter_w.value = aj["iter"]
            if "c" in aj: self.c_real_w.value, self.c_imag_w.value = aj["c"]
            if "d" in aj: self.d_w.value = aj["d"]
            if "p" in aj: self.p_w.value = aj["p"]
            if "R_nova" in aj: self.R_w.value = aj["R_nova"]
            if "h_pop" in aj: self.h_w.value = aj["h_pop"]
            if "seq" in aj: self.seq_w.value = aj["seq"]
            if "abc" in aj:
                a, b, cc, dd = aj["abc"]
                self.a_w.value, self.b_w.value = a, b
                self.abc_c_w.value, self.d_abc_w.value = cc, dd
        finally:
            self._cambios_bloqueados = False
        self._render()

    def _actualizar_visibilidad(self):
        activos = META[self.tipo]["params"]
        pares = {"c": (self.c_real_w, self.c_imag_w), "d": (self.d_w,), "p": (self.p_w,), "R": (self.R_w,), "h": (self.h_w,), "seq": (self.seq_w,), "abc": (self.a_w, self.b_w, self.abc_c_w, self.d_abc_w)}
        for w in self._todos_param: w.layout.display = "none"
        for clave in activos:
            for w in pares.get(clave, ()): w.layout.display = ""

    def _on_click(self, event):
        if self._cine: return
        alt, shift = event.get("altKey", False), event.get("shiftKey", False)
        if not META[self.tipo].get("zoomable", True): return
        px, py = event.get("offsetX", None), event.get("offsetY", None)
        if px is None: return
        W, H = self._dims()
        px *= self._factor; py *= self._factor
        x0, x1 = self.xlim; y1, y0 = self.ylim[1], self.ylim[0]
        dx = x0 + (x1 - x0) * px / W
        dy = y1 - (y1 - y0) * py / H
        self.center = (dx, dy)
        if alt: self._render()
        else: self._zoom(0.5 if not shift else 2.0)

    def _on_png(self, b=None):
        nombre = f"infinito_{self.tipo.replace(' ', '_')}_{int(time.time())}.png"
        PILImage.open(io.BytesIO(self.imagen.value)).save(nombre)
        with self.out:
            clear_output(wait=True)
            print(f"✔ PNG guardado: {nombre}")
            _descargar(nombre)

    def _frames_actuales(self):
        return dict(tipo=self.tipo, center=self.center, scale=self.scale, iter=self.iter_w.value, res=self.res_w.value, c=(self.c_real_w.value, self.c_imag_w.value), d=self.d_w.value, p=self.p_w.value, R_nova=self.R_w.value, h_pop=self.h_w.value, seq=self.seq_w.value or "AB", abc=(self.a_w.value, self.b_w.value, self.abc_c_w.value, self.d_abc_w.value), palette_idx=self.palette_w.value, invert=self.invert_w.value)

    @staticmethod
    def _render_frame(cfg, W, H):
        m = META[cfg["tipo"]]
        if m.get("portrait"): W, H = H, W
        cx, cy = cfg["center"]; s = cfg["scale"]
        xlim = (cx - s / 2, cx + s / 2)
        ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
        rgb, xl, yl = generar_fractal(cfg["tipo"], W=W, H=H, xlim=xlim, ylim=ylim, max_iter=cfg["iter"], palette_idx=cfg["palette_idx"], invert=cfg["invert"], c=cfg["c"], d=cfg["d"], p=cfg["p"], abc=cfg["abc"], h_pop=cfg["h_pop"], seq=cfg["seq"], R_nova=cfg["R_nova"])
        return rgb, xl, yl

    def _on_gif(self, b=None):
        cfg = self._frames_actuales(); W, H = 480, 336; n = 24
        s0, s1 = cfg["scale"], cfg["scale"] * 0.02
        base = META[cfg["tipo"]]["view"][2]
        factores = np.geomspace(1.0, s1 / s0, n)
        frames = []
        t0 = time.time()

        with self.out:
            clear_output(wait=True)
            prog = widgets.IntProgress(value=0, min=0, max=n, description='Renderizando GIF:')
            display(prog)

        for i, f in enumerate(factores):
            cfg_i = dict(cfg); cfg_i["scale"] = s0 * f
            prof = max(0.0, math.log2(base / cfg_i["scale"]))
            cfg_i["iter"] = int(min(1000, max(60, cfg["iter"] + 30 * prof)))
            rgb, _, _ = self._render_frame(cfg_i, W, H)
            frames.append(PILImage.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)))
            prog.value = i + 1

        nombre = f"infinito_{cfg['tipo'].replace(' ', '_')}_{int(time.time())}.gif"
        frames[0].save(nombre, save_all=True, append_images=frames[1:], duration=120, loop=0)
        with self.out:
            clear_output(wait=True)
            print(f"✔ GIF guardado: {nombre} ({time.time() - t0:.1f} s, {n} frames)")
            display(IPImage(filename=nombre))
            _descargar(nombre)

    def _on_cine(self, b=None):
        guardado = self._frames_actuales()
        self._cine = True; self._cambios_bloqueados = True
        try:
            base = META[self.tipo]["view"][2]
            for i in range(18):
                self.scale /= 1.18
                prof = max(0.0, math.log2(base / self.scale))
                self.iter_w.value = int(min(1000, META[self.tipo]["iter"] + 30 * prof))
                self._render()
            with self.out:
                clear_output(wait=True)
                print("🎬 Modo cine terminado.")
        finally:
            self._cine = False; self._cambios_bloqueados = False
            self.center = guardado["center"]; self.scale = guardado["scale"]
            self.iter_w.value = guardado["iter"]
            self._render()

    def _on_galeria(self, b=None):
        with self.out:
            clear_output(wait=True)
            print("🖼 Generando galería...")
            ruta = galeria(descargar=True)

    def _render(self):
        cfg = self._frames_actuales()
        W, H = self._dims()
        t0 = time.time()
        rgb, xl, yl = self._render_frame(cfg, W, H)
        dt = time.time() - t0
        self.xlim, self.ylim = xl, yl
        self.imagen.value = _rgb_a_bytes(rgb, flip=True)

        disp_w = min(W, 650)
        disp_h = int(H * disp_w / W)
        self._factor = W / disp_w
        self.imagen.layout = widgets.Layout(width=f"{disp_w}px", height=f"{disp_h}px")

        m = META[self.tipo]
        cx, cy = self.center
        self.titulo.value = f"<div style='font-size:18px; margin-bottom:5px;'><b style='color:#2c3e50;'>🌟 {self.tipo}</b> <span style='color:#3498db; font-family:monospace;'>{m['formula']}</span></div>"
        self.status.value = f"<span style='color:#7f8c8d;font-size:12px; font-family:monospace;'>⏱ {dt:.2f} s · {W}x{H} · iter {cfg['iter']} · zoom ×{m['view'][2] / self.scale:.1f} · centro ({cx:.4g}, {cy:.4g})</span>"
