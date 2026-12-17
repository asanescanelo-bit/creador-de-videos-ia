# El cerebro de la aplicación

Aquí está todo lo que la app sabe. No depende de la memoria de ningún chat.

| Qué | Para qué |
|---|---|
| `guias/investigacion.md` | Cómo buscar y en qué sitios confiar |
| `guias/guion.md` | Cómo entender un tema, elegir el enfoque y contarlo |
| `guias/ejemplos.md` | Dos guiones buenos y uno malo, comentados |
| `guias/animacion.md` | Cómo hacer actuar a los personajes |
| `guias/sonido.md` | Cómo suena todo: volumen, música, efectos y control de calidad |
| `sonido.json` | Los números de esa guía: volumen, picos, niveles |
| `guias/lecciones.md` | Lo aprendido de los videos que no gustaron |
| `biblioteca.db` | Páginas ya leídas, buscables por significado, y los cambios pedidos. Solo en esta PC |
| `buscador.key` | Opcional: clave de Tavily, un segundo buscador. Solo en esta PC |

La app lee las guías cada vez que crea un video. **Si editas una, el siguiente video ya la usa.** Solo cuenta lo que está entre `INICIO` y `FIN`.

Para ver qué hay en la biblioteca: `python animaciones/biblioteca.py`
