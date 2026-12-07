# ALQUIMIA.md — Guía de los Shorts de Alquimia Visual

## Formato
- Vertical 1080x1920, 30 fps, duración exacta.
- Loop perfecto: el último cuadro es igual al primero.

## Texto
- Gancho fijo arriba, frase y firma.
- La frase es legible desde el cuadro 0.

## Sonido
- La voz es siempre la grabación del usuario (carpeta `voz/`). Nunca se genera TTS.
- Sin música: la agrega el usuario en edición.
- Solo efectos de sonido sutiles, que salen de lo que pasa en el video.
- El ambiente cierra igual que abre, para que el loop no salte.

## Entrega
- Archivo `alquimia_XX.mp4` más una miniatura del cuadro 0.
- Verificar el loop con ffmpeg.

## Escena
La escena es protagonista, no un fondo quieto.

- **Profundidad:** siempre al menos 3 capas con profundidad (cielo o fondo, plano medio, primer plano), que se mueven a distinta velocidad.
- **Luz:** una luz que cambia de color o intensidad a lo largo del ciclo y vuelve a su estado inicial al cerrarlo.
- **Partículas o clima:** siempre hay alguno, por ejemplo polvo, chispas, lluvia, estrellas o niebla.
- **Figuras:** son siluetas que actúan la frase.
- **Frase:** es legible desde el cuadro 0 y recibe la luz del ambiente, sin competir con la escena.
