# Pixel Quest Adventure: escenas en estilo 2.5D (hd-2d)

Escenas de la serie en el estilo **2.5D Pixel Art** de la biblioteca Lemo-Opuscar: dioramas en three.js con texturas
de píxel, sprites planos iluminados que proyectan sombra, cámara alta en 3/4, profundidad de campo, tilt-shift, bloom
y viñeta. 1080×1920 (9:16), 30 fps.

| Página | Escena | Duración | Sonido |
|---|---|---|---|
| `viaje.html` | **Rumbo al desierto**: el grupo viaja sobre un gólem por el bosque nocturno, sobre cabras aladas de tres cuernos entre riscos, sobre un hipopótamo kappa turquesa por el gran río, y llega a pie al desierto. Tratamiento en `TREATMENT.md` | 38 s | Solo SFX |
| `nido.html` | **El nido**: el caballero atrapa al vuelo un nido roto y lo reconstruye ramita a ramita en un roble de otoño al atardecer; lo forra con un mechón de su penacho y los petirrojos vuelven a casa. Cierra con la transición del libro y la cita de Emerson («amor» y «sueños» resaltados). Tratamiento en `TREATMENT-nido.md` | 34 s | Solo SFX |

Archivos: `viaje.js` (render, transiciones), `story.js` (línea de tiempo y textos), `ui.js` (rótulos), `art.js`
(monturas y carga del grupo), `common.js`, un archivo por escenario (`forest.js`, `cliffs.js`, `river.js`,
`desert.js`), `audio.js` (efectos), `lib/` (motor de Lemo-Opuscar, MIT, ver `CREDITS`).

El nido: `nido.js` (render, ilustración congelada y fundido al libro), `nido_story.js` (tiempos, planos, cita),
`nido_set.js` (el roble, el cielo, las cámaras y quién hace qué en cada instante), `nido_art.js` (poses del caballero
hechas a partir del sprite del canon, petirrojos, nido por etapas), `book.js` (la página del libro, fuente pixel 3×5),
`nido_audio.js` (efectos).

Usa módulos ES, así que hay que abrirlo por http, no con file:// (por ejemplo `npx http-server experiments` y abrir
`/hd-2d/viaje.html?t=20` para ver un instante; `?only=river` construye solo un escenario).

## Exportar

```bash
experiments/hd-2d/build.sh            # Rumbo al desierto (WORKERS=3 por defecto)
experiments/hd-2d/build-nido.sh       # El nido → out/nido/
```

Genera en `out/`: `viaje.mp4`, `viaje-sfx.wav` (la pista de efectos aparte, normalizada a −16 LUFS con pico de
−1 dBTP), `subtitles_es.srt` (el texto en pantalla, ya incrustado en la imagen) y `poster.jpg`. Necesita Node con
Playwright (Chromium) y ffmpeg; usa `experiments/spike-25d/capture.cjs --serve` (con `--from/--to` reparte los cuadros
entre varios procesos).
