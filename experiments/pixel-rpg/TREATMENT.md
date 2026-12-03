# El desierto (Pixel Quest Adventure, escena 18)

Estilo: **16-bit Pixel RPG** de la biblioteca Lemo-Opuscar, adaptado al formato del autor. El cuadro es un framebuffer
indexado de 180×320 escalado ×6 a 1080×1920 (9:16) a 30 fps. Usa la paleta ENDESGA-32 más índices protegidos: el azul
del colgante del rōnin y el rojo de la Luna Roja, que ningún efecto de paleta toca. Los degradados van con tramado
Bayer 4×4 y las transiciones son mosaico, pasos de paleta y destellos por tabla (nunca alfa). Solo lleva efectos de
sonido; la música la pone el autor.

**El sistema de juego escondido:** un combate perdido que el menú no puede resolver. El único objeto que queda no
sirve en batalla («Colgante azul ×1: un regalo de su madre»), y aun así es lo que da la vuelta al combate.

| Tiempo | Plano | Qué pasa | Recurso nativo |
|---|---|---|---|
| 0–4,4 s | Combate fijo: enemigo arriba, el grupo de espaldas, estado abajo | Gancho en el cuadro 0: «¡REY ESCORPIÓN usa AGUIJÓN!». El golpe deja a 5 en KO (parpadeo a 12 fps, nombres en gris); el rōnin queda de rodillas con HP 1 | Combate ya en curso con HP bajo, la interfaz cuenta la derrota |
| 4,4–7,6 s | Fijo, menú en el tercio inferior | ATACAR → TÉCNICA → OBJETO; la poción está agotada (zumbido de error); el cursor se para sobre el colgante y deja de oscilar (la duda). Dos latidos; la paleta colapsa 16 → 8 → 4 y solo el colgante conserva el azul | Colapso de paleta, color protegido, el cursor que vacila |
| 7,6–14,2 s | Recuerdo a media resolución (90×160), 4 tonos | Mosaico hacia el pasado: patio con cerezo, la madre de rodillas le tiende el colgante al niño. «Si un día te pierdes, busca su luz.» / «Nunca estarás solo, mi niño.» | Cambio de época (menos colores = más antiguo), el único color es el colgante |
| 14,2 s | Corte por coincidencia | El colgante azul queda en el mismo punto de la pantalla en las dos épocas: (102, 189) | Corte por color protegido |
| 14,2–19,6 s | Combate en el presente gris | «Madre... guíame.» El color vuelve a inundar la pantalla desde el colgante (onda de tramado). Sube al nivel 13, HP 1 → 120, aprende LUZ DEL ROMBO | Inundación de color, subida de nivel |
| 19,6–23,4 s | Combate | Salto, carga, rayo de rombos, 9999 de daño, parpadeo KO del escorpión y disolución; 0,65 s de silencio total; «¡Victoria!»; el grupo se levanta | Silencio después del golpe |
| 23,4–26 s | Combate | Cae el FRAGMENTO DE LUNA ROJA (1/4) en rojo protegido | Fanfarria de objeto |
| 26–32 s | Mapa del mundo (cruce en mosaico) | Ruta desierto → laguna → imperio → montes élficos → Luna Roja; «¡PARTIDA GUARDADA!»; menú final «¿A qué aldea vamos ahora? 2 / 3 / 4», «¡Comenta 2, 3 o 4!», CONTINUARÁ... | Menú como llamada a comentar |

**Sonido** (sintetizado y triturado según la época): blips de texto con un tono para cada personaje, cursor, selección,
zumbido de error, golpe, bajada de HP, parpadeo KO, un «bit-drop» por cada paso de paleta, un latido (el único sonido
orgánico, sin triturar), viento y campanitas en 4 bits durante el recuerdo, destello ascendente, fanfarria de nivel,
carga, rayo, estallido, silencio total, victoria, chispas, objeto, tics de guardado y campanita de partida guardada.
Eco estilo 16-bit (180/270/370 ms) en el presente; mono a 4 bits en el recuerdo.

**Frente a la demo de la biblioteca:** la estructura, la apertura, el plano firma, la cámara, el sonido y el final
son distintos. La demo es un pasillo con desplazamiento lateral, archivos de guardado como recuerdos, el ascenso por la
puerta y música con voz. Esta escena es un combate fijo con menú, un corte de color protegido, el mapa del mundo y
solo efectos de sonido.
