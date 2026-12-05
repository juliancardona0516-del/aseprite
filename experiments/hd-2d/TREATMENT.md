# Rumbo al desierto (Pixel Quest Adventure, escena 19)

Estilo: **2.5D Pixel Art** de la biblioteca Lemo-Opuscar. Un diorama 3D (three.js) hecho de cajas y cilindros con
texturas de píxel, con personajes y monturas como sprites planos que reciben la luz y proyectan sombras recortadas.
Cámara alta en 3/4 que siempre mira hacia abajo, profundidad de campo y tilt-shift, bloom y viñeta. Cada escenario
tiene dos temperaturas: un ambiente frío o neutro y una luz práctica cálida. 1080×1920 (9:16), 30 fps, 38 s. Solo lleva
efectos de sonido; la música la pone el autor.

**Idea:** el viaje del grupo hasta la primera aldea de la ruta a la Luna Roja (escena 15c). Cada escenario tiene su
propia montura, y la escena termina donde empieza la 18 (el combate en el desierto).

| Tiempo | Escenario | Montura y plano | Qué pasa |
|---|---|---|---|
| 0–9,2 s | **I · El bosque del gólem** (noche) | Gólem de piedra con musgo, runas cian y un farol en la espalda. Arranca en primer plano del ojo y del orbe del mago y se abre a un travelling lateral alto | Gancho en el cuadro 0 con el título «RUMBO AL DESIERTO». Pisadas que sacuden la cámara, luciérnagas, setas que brillan, rayos de luna. Mago: «El gólem conoce el camino. ¡Sujetaos!» |
| 9,2–18 s | **II · Los riscos de las cabras aladas** (amanecer) | Seis cabras blancas con dos cuernos dorados en espiral, un tercer cuerno en la frente y alas de plumas lavanda, un jinete en cada una. Gran plano general en tilt-shift y luego en paralelo a la formación | Pilares de roca sobre un mar de niebla rosa, sol bajo y cálido, rachas de viento. Lyra: «¡¿Desde cuándo las cabras vuelan?!» |
| 18–27 s | **III · El gran río** (mañana) | Hipopótamo turquesa con caparazón de tortuga como silla y el plato del kappa en la cabeza (flequillo verde y agua que brilla), nadando a 7 m/s. Arranca a ras del agua entre juncos y pasa a un travelling alto | Estela, espuma en la proa, rocas con espuma, juncos que pasan en primer plano. Rōnin: «…¿Ese hipopótamo lleva sombrero?» / Caballero: «Es un kappa. No le derrames el plato.» |
| 27–38 s | **IV · El desierto** (atardecer) | A pie. El hipopótamo se queda en el oasis. La cámara acompaña al grupo y luego sube hasta un gran plano general en tilt-shift de la aldea | Las ventanas se encienden una a una (campanitas), las antorchas de la puerta, las estrellas. Héroe: «Primera aldea. Aguanta, princesa… ya vamos.» Cierre: «PRIMER DESTINO: EL DESIERTO» + «¿Qué montura elegirías? Gólem · Cabra alada · Hipopótamo kappa ¡Comenta!» |

Las transiciones son fundidos cortos a negro (0,3 s de salida y 0,4 s de entrada) con un golpe de viento, y una tarjeta
de capítulo (Cinzel + Cormorant Garamond) sobre la imagen del nuevo escenario.

**Sonido (solo efectos, sintetizados):** bosque: viento nocturno, grillos, búho, pisadas del gólem (golpe grave y
grava) y zumbido de las runas, con un destello del orbe en el gancho. Riscos: viento con rachas, aleteos y balidos.
Río: corriente, chapoteos de cada brazada, resoplidos del hipopótamo, el plato que salpica y pájaros. Desierto: viento,
pasos en la arena, crepitar de antorchas, una campanita por ventana, un golpe grave con acorde brillante en el título
final, campanas en las tarjetas y en la llamada a comentar.

**El grupo** son los sprites del canon (`experiments/characters/png`): de pie, recortados por la cintura cuando van
montados, y caminando en el desierto. Las monturas y los escenarios están dibujados en código píxel a píxel (`art.js`
y los archivos de cada escenario).
