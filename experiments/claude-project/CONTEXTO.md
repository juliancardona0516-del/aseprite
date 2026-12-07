# Pixel Quest Adventure: contexto del espacio de trabajo

Resumen para cargar en un proyecto de Claude. Cubre quién es el proyecto, qué se ha hecho, cómo se hace y qué
preferencias hay que respetar. Las instrucciones de trabajo detalladas están en `skills.md`.

## 1. El proyecto

**Pixel Quest Adventure** es una serie de cortos en pixel art que el autor publica en sus redes (formato vertical
9:16, pensados como Shorts/Reels/TikTok). Cada corto es una escena breve de un grupo de aventureros en un mundo
de fantasía medieval, que suele cerrar con una frase o cita en pantalla. El autor pone la música después en su
editor; los cortos llevan solo efectos de sonido.

**Repositorio:** `juliancardona0516-del/aseprite` (un fork de Aseprite). Rama de trabajo:
`claude/pixelbolt-skill-install-l0711a`. El código de Aseprite (`src/`, `laf/`, CMake) no se toca nunca; todo el
trabajo de video vive aparte, en `experiments/` y `.claude/skills/`.

## 2. Personajes (canon visual)

| Personaje | Rasgos fijos |
|---|---|
| **El caballero** | Armadura, el más sereno del grupo; aparece con el mago y con la aventurera |
| **El mago** | Túnica y sombrero; protagonista de la escena de la luna y los recuerdos |
| **Lyra Sakuraen (la aventurera de pelo rosa)** | Pelo rosa, vestido blanco, cinturón dorado, gema cian; bailarina y cantante (el bambú, la playa) |
| **El héroe de pelo rojo** | Armadura azul y espada esmeralda; pescador (el pez gigante), se mira en la cascada |
| **El arquero rubio** | Pelo rubio con coleta, oreja de elfo, capa verde, carcaj; la escena de la ventana y las auroras |
| **El rōnin** | Pelo azul, sombrero de paja cónico (kasa), kimono blanco con nubes doradas, faja roja, hakama oscuro, espada roja; lleva el colgante azul que le regaló su madre. De niño: pelo azul alborotado, el mismo kimono blanco con faja roja |
| **El villano (demonio rojo, «el Ogro Rojo»)** | Piel roja muy musculosa, pelo negro largo, cuernos curvos, ojos azules brillantes con destellos, cicatrices en X en pecho y hombro, guanteletes negros de pelaje con garras, cinturón con placa y escarcelas en chevrón, rodilleras y grebas con púas, gran hacha oscura. Boceto original del autor |
| **Los orcos azules** | Más pequeños que el villano, piel azul, colmillos, garrotes, lanzas y antorchas; su ejército |
| **La madre del rōnin** | Kimono rojo intenso con flores de cerezo y obi dorado, pelo negro recogido con kanzashi; le canta a su hijo y le regala el colgante |
| **La princesa** | Kimono rosa con flores blancas, obi rojo, pelo negro largo con flequillo recto, pequeña tiara dorada; llevaba un colgante azul igual al del rōnin (el jefe orco se lo quitó) |
| **El jefe orco** | Orco azul mucho más grande y corpulento que los demás (casi el doble de alto), cinta roja en la cabeza, hombrera de púas, sin arma; lo protege un campo de fuerza morado que repele los ataques; rapta a la princesa |
| **El colgante** | Rombo azul brillante (facetas azules, brillo cian), con cordón rojo |
| **La tortuga gigante** | Dorado opaco, con barba; se traga a los cinco aventureros |

Los cinco aventureros juntos son "el grupo" (escena de la fogata y la tortuga, escena del viaje).

## 3. Escenas hechas (en orden)

| # | Escena | Qué pasa | Cierre |
|---|---|---|---|
| 1 | Historia de los relojes | Película de 20 s estilo grabado, 1080p, con música (prueba inicial de motion-kit) | — |
| 2 | El viaje | Los 5 viajeros estilo anime atraviesan varios escenarios de fantasía medieval, 20 s, 9:16 con música | — |
| 3 | El atardecer (plot twist) | El caballero y el mago miran el atardecer; giro: la villa arde | — |
| 4 | El baile en el bambú | El caballero sentado mira bailar a la aventurera de pelo rosa; libro | «Mil misiones, una aventura, muchos tesoros, pero nada se compara a la verdadera esencia de amar» |
| 5 | La gran pesca | El héroe de pelo rojo pesca un pez gigantesco | Solo SFX |
| 6 | Recuerdos en la luna | El mago mira la luna; los recuerdos aparecen con **una sola palabra** cada uno (p. ej. «Amor»); libro | «Recordar es volver a pasar por el corazón» — Eduardo Galeano |
| 7 | La taberna (letra) | Diálogo mago/caballero con letra en pantalla a 74 BPM; el audio del short empieza justo en «Spanish» | Letra sincronizada |
| 8 | El reflejo | El héroe de pelo rojo se mira en una cascada (armadura azul, espada esmeralda) | «Fijarse metas es el secreto para un futuro grandioso» — Tony Robbins |
| 9 | La tortuga | Los 5 en una fogata dentro de una cueva; es una tortuga gigante dorada con barba; abre la boca y caen; bosque y aldea estilo Japón | — |
| 10 | Spike 2.5D | Prueba técnica: sprites como billboards en una escena 3D ortográfica | — |
| 11 | Wakayama | El rōnin (pelo azul, con rostro) y el dragón ante la pagoda y la cascada de Nachi; 3 momentos | — |
| 12 | La ventana (auroras) | El arquero rubio sentado en una ventana: montaña nevada, auroras boreales, estrella fugaz | «Vivir es un instante, la obra maestra permanece, admírala mientras puedas» |
| 13 | El trono | Castillo negro bajo luna roja, zoom a la ventana del trono; el demonio ruge y ordena a los orcos azules destruir la aldea; la aldea arde | Solo SFX |
| 14 | El colgante | Flashback del rōnin: de niño en un patio de Kioto lleno de cerezos, su madre en kimono le canta y le regala un colgante azul en forma de rombo; en el presente el colgante brilla en su mano | «Recordar es fácil para el que tiene memoria, olvidar es difícil para el que tiene corazón» — Gabriel García Márquez |
| 15 | El reino (1.ª parte) | Castillo japonés en la montaña (según una pintura de referencia del autor) atacado por orcos azules; el grupo los vence; el jefe orco (cinta roja) rapta a la princesa del kimono rosa, le arranca su colgante azul y se la lleva por la puerta del castillo; el grupo ataca al jefe pero un campo de fuerza morado repele flechas, magia y golpes; el rōnin llega tarde; el héroe de pelo rojo ve su colgante igual y lo acusa («¡DEVUÉLVELA!» / «¡NO FUI YO!»), duelo | «CONTINUARÁ...» |
| 15b | El reino (2.ª parte) | Continúa el duelo héroe/rōnin con varios choques; en el último, el colgante del rōnin proyecta (holograma cian) a la princesa como rehén del Ogro Rojo en su castillo negro; detienen la pelea: «NO FUISTE TÚ...» / «¡VAMOS POR ELLA!»; el grupo se reúne | «CONTINUARÁ...» |
| 15c | La ruta a la Luna Roja | Gancho en el segundo 0 (portal + pregunta), el grupo con el rōnin traza la ruta: mapa con 4 aldeas (desierto, laguna, gran imperio, montes nevados de los elfos, donde está la llave para pasar a la dimensión de la luna roja) | Llamada a la acción: «¿QUÉ ALDEA VISITARÍAS PRIMERO? COMENTA 1, 2, 3 O 4» |
| 16 | La canción de Lyra (2.5D, bucle de 15 s) | Playa al atardecer: cielo ámbar, banda de nubes carbón, rayos sobre el mar, arena mojada; Lyra canta en la orilla con aura, notas y motas en tonos fríos; destello en la nota alta | «Ley Multiversal #1: Ama aquellos lugares que sacan lo mejor de ti» (sale durante el video) |
| 17 | La noche del fénix (2.5D) | El grupo con el rōnin en una fogata; se duermen, el mago queda despierto y un fénix de muchos colores cruza el cielo y llena la noche de color. Sin diálogos; luz ambiental diferencial (aura de la fogata y del fénix calculada por píxel) | Transición del libro: «Un viaje se vive 3 veces: cuando lo soñamos, cuando lo vivimos y cuando lo recordamos» — Anónimo |
| 18 | El desierto (estilo pixel-rpg) | Aldea 1/4. Combate perdido: el Rey Escorpión deja a 5 en KO, solo queda el rōnin con HP 1; el menú duda sobre el colgante, la paleta colapsa y aparece un recuerdo en 4 tonos (la madre le da el colgante: «Si un día te pierdes, busca su luz.»); corte por el azul protegido, «Madre... guíame.», el color vuelve desde el colgante, sube de nivel, LUZ DEL ROMBO, victoria, FRAGMENTO DE LUNA ROJA (1/4), mapa y partida guardada | «¿A qué aldea vamos ahora?» 2 Laguna / 3 Imperio / 4 Montes élficos, «¡Comenta 2, 3 o 4!», CONTINUARÁ... |
| 19 | Rumbo al desierto (estilo 2.5D hd-2d de Lemo-Opuscar) | Viaje hasta la aldea 1/4 con una montura por escenario: bosque nocturno sobre un gólem de piedra con runas y farol; riscos al amanecer sobre seis cabras aladas de tres cuernos; el gran río sobre un hipopótamo turquesa con caparazón y plato de kappa, a toda velocidad; llegada a pie al desierto al atardecer (el hipopótamo se queda en el oasis, las ventanas se encienden) | «PRIMER DESTINO: EL DESIERTO» + «¿Qué montura elegirías? Gólem · Cabra alada · Hipopótamo kappa ¡Comenta!» |
| 20 | El nido (estilo 2.5D hd-2d de Lemo-Opuscar) | El caballero atrapa al vuelo un nido roto que arrancó el viento de un roble de otoño (hojas naranjas, atardecer vibrante con sol de píxel, montes violetas); lo reconstruye ramita a ramita, lo forra con un mechón de su penacho y los dos petirrojos vuelven a casa; se sienta a su lado y el plano se congela | Transición del libro: «Una casa está hecha de paredes y vigas; un hogar se construye con amor y sueños» — Ralph Waldo Emerson («amor» y «sueños» resaltados) |

Dónde está cada una en el repo:
- Escenas 2–9, 14 y 15 (Canvas 2D): `experiments/pixel-quest/` (`journey`, `twist`, `dance`, `fish`, `moon`, `tavern`, `refl`,
  `turtle`, `pendant`, `kingdom`, `kingdom2`, `route`). Comparten `journey.js` (personajes y escenarios) y el runtime de motion-kit (`pixel.js`, `chip.js`).
- Escenas 10–13, 16 y 17 (2.5D, three.js): `experiments/spike-25d/` (`index`, `wakayama`, `aurora`, `throne`, `lyra`, `phoenix`).
- Escena 18 (estilo pixel-rpg de Lemo-Opuscar, 180×320 indexado): `experiments/pixel-rpg/` (`desierto`, `build.sh`).
- Escenas 19 y 20 (estilo 2.5D hd-2d de Lemo-Opuscar, three.js por módulos, se sirve por http): `experiments/hd-2d/`
  (`viaje` + `build.sh`; `nido` + `build-nido.sh`).
- La escena 1 (relojes) no se conservó.
- Renders en solitario de cada personaje (PNG nativo, ampliado y ficha): `experiments/characters/png/`, regenerables con
  `node experiments/characters/export.cjs`.

## 4. Preferencias del autor (respetar siempre)

- **Formato:** vertical 9:16, 1080×1920, 30 fps. Pixel art real: resolución interna 180×320 escalada ×6 sin suavizado.
- **Sonido:** sin música de fondo («de eso me encargo yo»). Solo efectos de sonido prácticos estilo pixel/8-bit.
  Entregar siempre la pista de efectos también por separado (`.wav`).
- **Frases finales:** en español, con fuente pixel 5×7 (con tildes), escritas a máquina en pantalla, con contorno.
  Si la cita tiene autor, se pone. Se corrige la ortografía (p. ej. «admírala» con tilde) y se avisa.
- **Proceso:** mostrar primero el plan como datos (estilo, tiempos, planos, eventos), luego el código, luego renderizar
  y revisar la hoja de contactos antes de entregar. Corregir por timecode.
- **Retención en Shorts (consejo de YouTube Studio):** empezar con acción o una pregunta en pantalla desde el cuadro 0
  (nada de intros lentas), que la historia se entienda sin ver lo anterior, y cerrar con una pregunta para comentar.
  Títulos de menos de 50 caracteres con el gancho al frente y 1–2 hashtags como máximo.
- **Idioma:** el autor escribe en español; responder en español.
- **No romper nada:** no tocar Aseprite ni la skill de Pixelbolt; los experimentos van aislados en `experiments/`.
- **Commits:** en la rama de trabajo; no abrir PR salvo que lo pida.

## 5. Herramientas instaladas

| Herramienta | Para qué | Dónde |
|---|---|---|
| **Pixelbolt 0.14.0** (skill `pixelbolt-pixel-art`) | Sprites, tiles, efectos (fuego, humo, agua) y animaciones cortas desde recetas JSON; exporta PNG/GIF/APNG | `.claude/skills/pixelbolt-pixel-art/` (en el repo); `npx -y pixelbolt@0.14.0 ...` |
| **motion-kit** (skill) | Videos dibujados con código en HTML/JS → MP4: pipeline, pixel/retro, chiptune, Three.js, hoja de contactos | `~/.claude/skills/motion-kit/` (clon de `kiselas/every-frame-is-code`) |
| **Playwright + Chromium** | Renderizar fotogramas de las páginas | preinstalado |
| **ffmpeg** | Codificar MP4, mezclar audio, extraer la pista de SFX | sistema |
| **three.js 0.160.0** | Escenas 2.5D | import map de jsDelivr; `capture.cjs` lo sirve en local |

## 6. Hallazgos técnicos del spike 2.5D (lo que funciona)

- **Billboards:** cada sprite es un plano paralelo a la pantalla, `rotation.set(-pitch, yaw, 0, 'YXZ')`. La fórmula
  vieja `−(90° − pitch)` estaba mal (se corrigió en todas las páginas).
- **Cámara ortográfica** a 16 px por unidad, ajustada a la rejilla de píxel en cada cuadro (sin temblor).
- **Profundidad:** capas a distinta z (cielo, montañas, escenario, primer plano) y una órbita lenta de la cámara
  (±4–7° de yaw) → parallax real.
- **Sombras planas:** el sprite proyectado sobre el suelo con una matriz de cizalla, en un color sólido de la paleta.
- **Suelo de baja frecuencia** (manchas grandes): con detalle fino "hierve" al mover la cámara.
- **Paleta cuantizada en shader** + tramado Bayer 4×4 para fundidos, destellos y oscurecidos.
- **Zoom sin romper el pixel art:** solo pasos enteros (×2) con un **sprite HD de doble densidad** (`ppu: 32`).
  Para un plano "un poco más cerca", renderizar a 135×240 y escalar ×8 (1 texel sigue siendo 1 píxel).
- **Determinismo:** `window.__draw(t)` dibuja cualquier instante; nada aleatorio sin semilla. El audio sale de
  `window.__renderAudio()` (OfflineAudioContext → WAV) y `capture.cjs` lo mezcla.
- Comando de exportación (desde `experiments/spike-25d/`): `node capture.cjs --page <escena>.html --out out/<escena>.mp4`;
  para las escenas 2D, `--page ../pixel-quest/<escena>.html`.
