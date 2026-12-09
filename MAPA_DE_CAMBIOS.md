# MAPA DE CAMBIOS — v3.3.1 → v4 (final mejorada)

Manuscrito: *Un marco vectorizado unificado para la exploración interactiva y reproducible de fractales de tiempo de escape, búsqueda de raíces y dinámica caótica* (build 3.3.1). Fecha: 2026-12-07. Este mapa responde, área por área, al informe ampliado de 20 áreas de mejora. Cada fila indica: estado tras la intervención v4, acción ejecutada aquí (con evidencia) y lo que queda para el autor.

**Principio aplicado:** ninguna afirmación numérica se dejó en el texto sin respaldo verificable en el paquete congelado; donde la verificación desmintió una afirmación previa, el texto se corrigió con el dato medido (dos casos: los efectos de tamaño ×3.05 y la composición Numba+compactación).

## Estado por área

| # | Área | Estado v4 | Acción ejecutada | Pendiente del autor |
|---|---|---|---|---|
| 1 | Originalidad/novedad | Hecho (v3.3.1 ya lo integraba; validado) | §1.3 separa «no novel» vs «novel»; contribuciones por régimen; sin compactación como novedad | Redacción final del párrafo de posicionamiento |
| 2 | Problema de investigación | Hecho | Tabla 2S (RQ→estado); veredictos por RQ en Conclusiones; regímenes 1-3 en §1.2 | Tabla de trazabilidad problema→experimento (sugerida, opcional) |
| 3 | Estado del arte | **Parcial — mejorado** | 4 referencias nuevas verificadas una a una: Przytycki & Urbański 2010 (repulsores conformes), Lam et al. 2015 (Numba, DOI), Pimentel et al. 2019 (reproducibilidad de notebooks), So et al. 2026 (muestreo en box-counting); bib: 30→34 entradas | Ampliar a 15–25 trabajos 2021–2026 (la regla del propio informe: solo con función argumentativa); matriz comparativa ampliada |
| 4 | Marco matemático | Hecho (v3.3.1) | Taxonomía Tabla 1; criterios de terminación por familia; nota de Eq. 1; κ para no sobrecargar c | Tabla matemática ampliada por familia (sugerida en suplemento) |
| 5 | H1–H4 / Proposición 1 | **Hecho con evidencia nueva** | Suite de estrés REAL ejecutada y liberada (`stress_h1.json`, Tabla 8S): longitudes 10³–10⁶, alineaciones {0,16,32,64} B, strides 2D no contiguos, permutaciones, NaN (H3), y kernel completo vs referencia escalar bit-exacto en 3 tamaños × 2 fractales; párrafo de evidencia reescrito al protocolo real; teorema vs evidencia separados | Re-ejecutar en un 2.º build de NumPy (SVML/AVX-512); Lean 4/Coq (Dir. 7) |
| 6 | Diseño experimental | Parcial | Se documentan las dos caveats reales del protocolo (orden fijo full→active, sin warmup) con mitigación declarada en Threats; interleaving verificado en el código | Re-ejecución con aleatorización de orden y warmup (recomendado); matriz 3×3×plataformas |
| 7 | Benchmarks comparables | **Hecho con corrección mayor** | Tres contrastes separados y re-etiquetados; **valores del Contraste 1 corregidos con cálculo directo**: mediana ×3.79 (no ×3.05), media ×3.53, razón de sumas ×3.16 (10.91/3.45); rango real 3.2× (no 2.2×) | Baseline Cython/GPU si se dispone |
| 8 | Modelo W_s | Hecho (v3.3.1) | Regresión por familia + LOFO en Tabla 4S; caveat de tautología declarado | Intervalos de predicción; predictores alternativos |
| 9 | Compactación adaptativa | **Corregido** | El texto afirmaba piloto con ρ=0.90, Popcorn/Sierpiński mejorados y recomendación por defecto — **no respaldado** por el JSON congelado (ρ=0.95, 3 escenas Mandelbrot/Newton). Reemplazado por los datos reales: ×1.25 (p=4.5e-8), ×1.34 (p=7.7e-13), control Newton ×0.78 (p=1.5e-16), bit-exacto por escena; recomendación = opt-in hasta validación completa (Dir. 4) | Validación completa de las 19 familias (Dir. 4) |
| 10 | Precisión numérica | Hecho (v3.3.1) | Lyapunov float32/64 separado; canales de propagación | ULP por iteración; referencia de precisión extendida |
| 11 | Warm start | **Hecho con evidencia nueva** | Criterios pre-registrados (v3.3.1) + **sensibilidad real a 5 semillas con pipeline completo** (`warmstart_seeds.json`, Tabla 5S): CV ≤ 2.8% en todas las distancias del warm start (la afirmación «below 3%» ahora está verificada); artefacto de CV relativo del cold W1 explicado con nota | Convergencia de muestra adicional (opcional) |
| 12 | Box-counting | **Hecho con evidencia nueva** | Resolución ±0.002 definida operativamente (LOSO: 0.0025–0.0035 en régimen de Ruelle; 0.0124 en el control) y efecto de borde cuantificado (refit con 7 escalas divisoras: +0.0041/​+0.0099/−0.0031); Tabla 9S; justificación Hausdorff-vs-boxcount vía Przytycki-Urbański; filas c=i/basilica/San Marco verificadas contra JSON | Resolución >4096², ventana extendida, mp-math (Dir. 2) |
| 13 | Lucas | **Corregido con hallazgo nuevo** | Jitter instrumental medido (7.2 ns, log liberado); **el sweep limpio n∈{512..4096} desmintió «the gap widens with n»**: la ventaja de Lucas cae de 3.7× a 0.45× — el DP vectorizado la supera desde n≈2048; texto y Tabla 9S corregidos; conclusión prudente mantenida | Curva con más n; alternativas con bibliotecas especializadas |
| 14 | Estadística | **Corregido** | Shapiro–Wilk calculado del CSV liberado: 10/12 crudo **y 10/12 en log** — la justificación por normalidad era falsa y se eliminó (MW U no la requiere); convención de signo de r_rb declarada y valores reales recalculados (12 familias: −1.000, separación completa); IC «0.001»→«0.0015 (máx 0.00142)»; empates y bilateralidad documentados | Potencia estadística formal (opcional) |
| 15 | Reproducibilidad | Hecho (v3.3.1)+ | Checklist R1–R6; roadmap honesto; 4 JSONs y 4 scripts nuevos añadidos a `verification/` y `experimentos/` del paquete | DOI Zenodo, commit hash, CI en verde |
| 16 | Generalización | Parcial (declarado) | Threats externos con mitigación; Numba como segundo «backend» medido | Replicación multiplataforma real |
| 17 | Validez interna/externa/constructo | Hecho (v3.3.1) | Taxonomía Wohlin con controles; caveats del protocolo añadidos | — |
| 18 | Discusión | Hecho (v3.3.1)+ | 6 bloques presentes; recortada la redundancia; ×3.05→×3.79 | Contrastar con los nuevos refs del área 3 |
| 19 | Conclusiones | Hecho | Veredictos por RQ con criterios; sin extrapolación; recorte de redundancia | — |
| 20 | Escritura/editorial | Hecho | Título bilingüe ≤30 palabras; resumen ES/EN; IMRaD («Materials and Methods» + «Results» explícitos); **6 flotantes** (límite 7); suplemento reconstruido S1–S9 + Figuras 1S–5S con referencias cruzadas correctas; errores de compilación del original corregidos (2 tablas con 6 campos y 5 columnas declaradas); APA 7; declaración IA detallada por herramienta | Recuento final del autor; carta de presentación |

## Correcciones de integridad (las más importantes)

1. **×3.05 → ×3.79** (abstract ×2, tabla, discusión, «what we do not report»): la mediana real de los 12 ratios es 3.785. El valor ×3.05 no aparece en ningún cálculo posible de la tabla publicada.
2. **r_rb**: el texto afirmaba +1.000 en 10 de 12 familias con excepciones «Multibrot y Halley (0.85–0.95)» — el JSON y el recálculo del CSV muestran −1.000 en las 12 (separación completa, p≈7×10⁻¹⁸). Convención declarada explícitamente.
3. **Shapiro–Wilk**: «9/12 crudo, 0/12 log» era falso (10/12 y 10/12 medidos); se eliminó la justificación por normalidad.
4. **Piloto adaptativo**: ρ=0.90 y mejoras de Popcorn/Sierpiński no constan en ningún registro; sustituido por el piloto congelado (ρ=0.95).
5. **Numba**: «composición con compactación 1.6–2.3×» es falsa en nuestro entorno (el puerto directo es 0.30–0.36× del throughput); reescrito como sub-resultado negativo deliberado con los datos medidos.
6. **Lucas**: «the gap widens with n» es falso (sweep limpio: la ventaja se invierte); corregido.
7. **Dos tablas del original no compilaban** (desalineación de columnas) — indicio de que la v3.3.1 nunca se compiló; corregido.

## Entregables v4

- `ACCEFYN_v4/main.tex` + `main.pdf` (20 págs., ~7,500 palabras de cuerpo)
- `ACCEFYN_v4/Informacion_suplementaria.tex` + `.pdf` (Tablas S1–S9, Figuras 1S–5S)
- `ACCEFYN_v4/Bibliografia.bib` (34 entradas, 4 nuevas verificadas)
- `create-your-infinity/` con `verification/` (17 archivos, +4 JSON nuevos) y `experimentos/` (4 scripts nuevos)
- `informe_revision_pares/` (informe de la auditoría previa, para trazabilidad)
