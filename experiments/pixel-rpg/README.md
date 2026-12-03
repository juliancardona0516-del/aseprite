# Pixel Quest Adventure: escenas en estilo pixel-rpg

Escenas de la serie en el estilo **16-bit Pixel RPG** (biblioteca Lemo-Opuscar): framebuffer indexado de 180×320
escalado ×6 a 1080×1920 (9:16, 30 fps), paletas por tabla, tramado Bayer, ventanas de RPG. Canvas 2D sin
dependencias: se abre directamente en el navegador (clic para reproducir con sonido).

| Página | Escena | Duración | Sonido |
|---|---|---|---|
| `desierto.html` | **El desierto** (aldea 1/4): combate perdido contra el Rey Escorpión, el colgante, el recuerdo de la madre, LUZ DEL ROMBO, el fragmento de la Luna Roja, mapa y pregunta para comentar. Tratamiento en `TREATMENT.md` | 32 s | Solo SFX |
| `sheet.html` | Hoja de modelos: poses del grupo, retratos, escorpión, figuras del recuerdo, fuente | — | — |

Archivos: `rpg.js` (motor: paletas, fuente con acentos, ventanas; adaptado de la demo de Lemo-Opuscar con licencia
MIT, ver `CREDITS`), `figures.js` (sprites y retratos), `desierto.js` (escena, línea de tiempo, efectos de sonido,
subtítulos).

## Exportar

```bash
sh experiments/pixel-rpg/build.sh
```

Genera en `out/`: `desierto.mp4`, `desierto-sfx.wav` (la pista de efectos aparte, normalizada a unos −15 LUFS con
pico de −1 dBFS), `subtitles_es.srt` (el texto en pantalla, ya incrustado en la imagen) y `poster.jpg`.
Necesita Node con Playwright (Chromium) y ffmpeg; usa el capturador de `experiments/spike-25d/capture.cjs`.
