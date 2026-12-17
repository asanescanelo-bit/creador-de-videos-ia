# Música

La app elige sola. Compara el tema, la emoción y la energía del video con cada pista, y evita las que sonaron hace poco.

Ya trae 24 piezas propias, de 8 estilos. Para sumar canciones:

1. Copia el archivo en esta carpeta.
2. Agrégalo en `catalogo.json`:

```json
{"archivo": "mi-cancion.mp3", "titulo": "Nombre", "autor": "Autor", "licencia": "Pixabay Content License",
 "origen": "https://pagina-de-donde-la-bajaste", "emociones": ["nostalgia", "serenidad"], "temas": ["historia", "familia"], "energia": 2}
```

**Si falta la licencia o el origen, la app no la usa.** Los archivos de audio se quedan en esta PC; a GitHub solo sube la lista.

- Emociones: orgullo, alegria, humor, nostalgia, tristeza, tension, misterio, esperanza, asombro, indignacion, serenidad.
- Temas: historia, guerra, cultura, comida, fiesta, naturaleza, familia, religion, politica, economia, tecnologia, ciencia, deporte, delincuencia, desastre, salud, diario.
- Energía: de 1 (muy calmada) a 5 (muy intensa). `"desde": 12` la empieza en el segundo 12.
