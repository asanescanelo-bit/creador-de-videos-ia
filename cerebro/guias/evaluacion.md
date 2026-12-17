# Evaluación

Un error crítico frena el video aunque lo demás sea excelente: no se promedia.

<!-- INICIO -->
CRÍTICO (hay que corregirlo): lo dibujado es falso o contradice la voz; no se ve aquello de lo que se habla; lo importante está cortado, tapado o fuera de cuadro; un texto no se puede leer; un objeto no se reconoce; pantalla vacía, rota o congelada.
MEJORA (se corrige si es barato): composición floja, espacio muerto, dos planos casi iguales seguidos, algo que distrae del punto principal.
GUSTO (no se toca): otra forma de hacerlo que también funcionaría.
<!-- FIN -->

## Quién revisa qué

| Qué | Cómo | Cuándo |
|---|---|---|
| Citas, cifras, causas saltadas, largo | código (`guionista.py`) | antes de dirigir |
| Claridad e interés del guion | oyente y editor (IA, notas con ejemplos) | antes de dirigir |
| Que lo pedido exista en el motor | código (`capacidades.py`) | al dirigir |
| Objetos cortados, encimados o minúsculos; escenas sin cambio | código (`evaluacion.py`, midiendo el motor) | antes de renderizar |
| Verdad de lo dibujado | verificador (IA) | antes de renderizar |
| Lo que se ve de verdad | crítico con fotos (IA) | antes de renderizar, y otra vez si corrigió |
| Pantalla negra o congelada, formato, duración | código, sobre el MP4 final | al final |
| Volumen, picos, silencios, voz sobre música, sincronía | código (`calidad.py`), sobre el MP4 final | al final |

Límites: dos correcciones de imagen y dos de sonido. Después se entrega con avisos, o no se entrega si queda algo crítico técnico.

## Cuándo sale un guion (desde el 14-12-2026)
La nota no decide sola. Cada falla se clasifica:
- **Crítica**: una cita que no está en su fuente, una cifra sin fuente, una frase que habla por mucha gente ("muchos creen") sin una cita que lo diga, no responder la pregunta, o un "mal" del editor en verdad, relaciones entre hechos o inventos (puntos 1, 4 y 5). El guion no sale.
- **Corregible**: la promesa del inicio sin responder al final, un cuidado de la explicación no respetado, una duda sobre la verdad aunque sea "regular", un "mal" en los otros puntos, dos o más dudas del oyente. Se intenta arreglar; si queda, el video sale y la falla va en `revisar.txt` y en el mensaje del bot.
- **Gusto**: lo demás. Se anota y no frena.
Máximo 3 vueltas más 1 con otra forma de contarlo. Si una vuelta no baja las fallas, se para. Cada vuelta guarda su texto, sus fallas, sus consultas y su costo en `examen.versiones`.

## Cuándo vale una revisión de imagen
La revisión guarda una huella del motor, la dirección y los dibujos. Si algo cambió, se vuelve a mirar antes de dibujar el video. Cada falla lleva un tipo fijo (cortado, pequeno, texto_compite, flota, vacio, no_muestra, ilegible, tosco…), para que la memoria reconozca cuando se repite en otro tema.
