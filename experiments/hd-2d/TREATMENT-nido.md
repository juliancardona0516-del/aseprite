# El nido (Pixel Quest Adventure, escena 20)

Estilo: **2.5D Pixel Art** de la biblioteca Lemo-Opuscar, como «Rumbo al desierto»: un diorama en three.js con
texturas de píxel, sprites planos iluminados que proyectan sombra, cámara alta en 3/4, profundidad de campo, tilt-shift
en el plano general, bloom y viñeta. Dos temperaturas: la luz cálida del atardecer de frente y a la derecha contra el
relleno frío lila del cielo. 1080×1920 (9:16), 30 fps, 34 s. Solo lleva efectos de sonido; la música la pone el autor.

**Idea:** un hogar se cae del árbol y el caballero lo vuelve a construir, ramita a ramita, y lo forra con su propio
penacho. Cierra con la cita de Emerson en el libro de la serie.

| Tiempo | Plano | Qué pasa |
|---|---|---|
| 0–3 s | Primer plano en el roble | **Gancho en el cuadro 0:** una ráfaga arranca el nido de una rama alta, las hojas naranjas vuelan, dos petirrojos chillan y revolotean. El caballero lo atrapa al vuelo (1,1 s) y lo apoya en el pecho. Título «EL NIDO» / «Un hogar se cayó del árbol.» abajo, para no tapar la caída |
| 3–8,5 s | Plano medio | Deja el nido roto en una horquilla de ramitas; los pájaros se posan en la rama. «Tranquilos… yo lo arreglo.» |
| 8,5–13 s | 3/4 desde la izquierda | Estira el brazo a las ramitas de arriba, parte una (caen hojas), la teje en el nido: el nido crece por etapas y los pájaros dan un saltito cada vez |
| 13–16 s | Gran plano general (tilt-shift) | El roble naranja en lo alto de la colina, el sol enorme poniéndose junto a la copa sobre montes violetas, el lago dorado; el caballero, diminuto, sigue trabajando |
| 16–19,5 s | Primer plano del nido | Se arranca un mechón rojo del penacho y forra el nido; los dos petirrojos entran volando y se acurrucan; tres corazones |
| 19,5–22,3 s | Plano final | Sentado en la rama junto al nido, con el sol detrás. «Listo. Ya estáis en casa.» Este cuadro se congela |
| 22,3–34 s | El libro | Fundido tramado (8×8) a la página: el último plano es la ilustración; la cita se escribe a máquina en la fuente pixel: «Una casa está hecha de paredes y vigas; un hogar se construye con **amor** y **sueños**.» — Ralph Waldo Emerson. «AMOR» en rojo con corazoncitos que suben y «SUEÑOS» en violeta con destellos; corazón que late, cinta roja con una hoja de otoño, hojas que caen sobre la página, página «20» |

**Sonido (solo efectos, sintetizados):** viento de la tarde entre las hojas, la ráfaga del gancho, chillidos de los
petirrojos y aleteos, el golpe metálico del guantelete al atraparlo, ramitas que se parten y se tejen, el roce del
mechón, grillos que empiezan con el ocaso, campanitas en los corazones; en el libro, el pase de página, la máquina de
escribir (más aguda en las palabras resaltadas), un arpegio cuando se iluminan «amor» y «sueños», y el latido.

**El caballero** es el sprite del canon (`experiments/characters/png/04-caballero`) con el escudo colgado a la espalda
para tener un brazo libre; sus poses (brazo abajo, adelante, arriba, al pecho, al penacho, sentado) se dibujan en
código a partir del mapa de píxeles del sprite (`nido_art.js`).
