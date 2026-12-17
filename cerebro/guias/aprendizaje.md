# Cómo aprende la app

1. **Registrar.** Cada video guarda en `cerebro/memoria.db` qué se pidió, qué enfoque y qué recursos usó, las notas, los errores, las correcciones y el consumo. Los cambios que pide la persona también.
2. **Proponer.** Si el mismo tipo de problema aparece en tres videos distintos, la app escribe una lección con `estado: propuesta`. Una propuesta **no se usa**.
3. **Aprobar.** Una persona la lee y decide:
   - `python animaciones/memoria.py` muestra lo pendiente
   - `python animaciones/memoria.py aprobar <nombre>` o `descartar <nombre>`
4. **Usar.** Solo entran las lecciones activas cuya condición coincide con el video.
5. **Revertir.** `python animaciones/memoria.py apagar <nombre>`. Las lecciones están en un archivo de texto con historial en GitHub.

Un comentario sobre un video no es una regla. "Muy estático" en uno no significa que todos necesiten más movimiento.

La app nunca cambia `principios.md` ni las demás guías.
