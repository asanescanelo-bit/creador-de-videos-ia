# Arquitectura del cerebro audiovisual

Auditoría del 14 de diciembre de 2026 sobre la versión `42e93ac`, hecha leyendo el código. La última sección dice qué quedó hecho y qué no.

## 1. Cómo era (AS-IS)

```mermaid
flowchart TD
  T[Telegram: modo_facil/bot.py] --> C[crear.py: crear]
  C --> A[cerebro.analizar: pregunta, modos, postura] --> I[investigar.investigar: web, Wikipedia, noticias, estudios, BCRP]
  I --> E[investigar.evaluar] --> P[guionista.preparar: comprender, concebir]
  P --> R[guionista.relatar: escribir, oyente, examinar] --> D[cuento.escribir: director]
  D --> V[cuento.verificar] --> O[voz.hacer] --> J[cuento.objetos: dibujos] --> RP[cuento.repasar: una mirada]
  RP --> N[render.video] --> S[sonido.mezclar] --> Q[calidad.revisar: solo audio y duración]
```

| Hallazgo | Dónde | Consecuencia |
|---|---|---|
| Las guías se leen al importar, solo entre `INICIO` y `FIN`, y van enteras | `biblioteca.guia`, `guionista.GUIA` | No hay selección: son instrucciones pegadas |
| El director recibe entera la guía de **escribir** guiones, con el texto ya aprobado | `cuento.MANUAL` | Gasto y ruido; nada le habla de dirección visual |
| Los mismos tres ejemplos y las mismas lecciones en todas las llamadas | `guionista._pedido` | Empuja a repetir |
| Los últimos 12 cambios pedidos van a todos los videos | `biblioteca.gustos` | Un comentario puntual se vuelve regla |
| Al pasar al director se borran `hechos` y `pruebas` de cada frase | `cuento.escribir` | La escena ya no sabe qué dato muestra |
| Claude informa tokens, costo y tiempo, y se descartan | `medida.preguntar` | No se puede saber si una mejora compensa |
| Los errores solo se imprimen | todo el flujo | La app no aprende |
| Las listas de gestos, lugares y objetos están copiadas a mano en Python | `cuento.py` | Pueden no coincidir con el motor |
| Una premisa falsa solo lleva a rechazar el pedido | `guionista._tonos` | No corrige con respeto |
| Las fotos se miran antes de corregir, nunca después | `cuento.repasar` | El video final no lo revisa nadie |
| `repasar` reescribe todo el guion visual para mover una cosa | `cuento.repasar` | Caro y arriesgado |
| Cambiar una escena vuelve a dibujar todos los cuadros | `render.video` | Lento |

### Por qué los videos se veían simples

1. **Instrucciones:** `animacion.md` solo hablaba de personajes: gestos, caras, reacciones.
2. **Motor:** todo se apoya en una línea de suelo fija (`PISO`); nada tiene altura, así que nada vuela, nada ni cae en arco. La cámara solo encuadra "todo" o una cosa, con acercamiento máximo de 1,75. Hay dos transiciones y se alternan solas, sin mirar el contenido. No hay luz dirigida.
3. **Recursos:** 36 objetos y 14 lugares pensados para historia del Perú. Sin gráficos de verdad (solo dos barras), sin mapas salvo el del Perú; lo demás cae en emojis.
4. **Planificación:** el formato exige que "alguien" haga "algo" en cada frase. Todo se vuelve teatro.
5. **Renderizado:** no limita el estilo; sí el tiempo, porque es un cuadro por vez.

Medido en los 11 videos guardados antes del de pulpos: personas en el 100 % de las escenas y planos cercanos en menos de 4 de cada 10.

## 2. Qué se investigó y qué se decidió

| Referencia | Qué aporta | Decisión |
|---|---|---|
| [Building effective agents](https://www.anthropic.com/research/building-effective-agents) | Flujos en código antes que agentes; escribir, criticar y corregir solo si hay criterios claros | **Patrón adoptado** |
| [LangGraph](https://docs.langchain.com/oss/python/langgraph/durable-execution) | Guarda el avance y retoma | Ya lo hacemos con archivos por etapa. **No se instala** |
| [CoALA](https://arxiv.org/abs/2309.02427) | Memoria episódica, semántica y procedimental; avisa que dejar que la IA escriba sus propios procedimientos es arriesgado | **Patrón adoptado**, con aprobación humana |
| Reflexion, ExpeL, Self-Refine | Aprender de intentos anteriores | Idea adoptada con cuidado. **No se leyeron los artículos**; es conocimiento previo |
| [FActScore](https://arxiv.org/abs/2305.14251) | Partir un texto en afirmaciones y comprobar cada una | Ya lo hacía `guionista`; ahora la prueba **viaja hasta la escena** |
| [Promptfoo](https://www.promptfoo.dev/docs/configuration/expected-outputs/) | Primero controles fijos y baratos, después un juez de IA | **Patrón adoptado** en `pruebas/` |
| DSPy | Optimiza instrucciones con muchos ejemplos medidos | Todavía no hay datos suficientes. No |
| LlamaIndex, Mem0, Letta | Índices y memoria | SQLite, FTS5 y los vectores que ya hay bastan. No |
| [Remotion](https://www.remotion.dev/docs/compare/motion-canvas), Motion Canvas, Manim | Animación con código | Obligan a rehacer el motor. Se toman ideas: cámara aparte de la escena, tiempos por evento. No |
| [Code2Video](https://github.com/zsyverse/awesome-code2video), [TheoremExplainAgent](https://arxiv.org/abs/2502.19400) | Planificador, programador y crítico que mira la imagen; ubicar por zonas | **Patrón adoptado** para las tomas a medida |
| [Transiciones animadas en gráficos](https://homes.cs.washington.edu/~jheer/files/2007-AnimatedTrans-InfoVis.pdf) | El movimiento debe corresponder al cambio del dato, por etapas | Adoptado en `animacion.md` y `graficos.js` |
| [Principios multimedia de Mayer](https://pmc.ncbi.nlm.nih.gov/articles/PMC7940870) | Quitar lo que sobra, señalar lo importante, voz e imagen a la vez | Adoptado |
| [Movimiento de cámara con motivo](https://nofilmschool.com/2018/06/key-good-camera-movement-motivation) | La cámara se mueve por una razón | Adoptado |
| [Volumen por plataforma](https://www.forasoft.com/learn/audio-for-video/articles-audio/lufs-targets-per-platform-2026) | TikTok no publica una cifra oficial | Se mantienen −16 LUFS y −1 dBTP |

## 3. Cómo es ahora (TO-BE)

```mermaid
flowchart LR
  subgraph Siempre
    PR[principios.md]
  end
  subgraph Segun la etapa y el tema
    G[guias por seccion] --- CA[casos en ejemplos.md] --- L[lecciones con condiciones]
  end
  PR & G & CA & L --> K[conocimiento.receta]
  K --> F[flujo en código: crear.py]
  M[motor JS] --> CP[capacidades.py] --> F
  F --> X[registro: llamadas, tokens, tiempos, errores]
  X --> ME[(memoria.db: videos y experiencias)]
  ME --> PO[lección propuesta] --> AL{el responsable aprueba} --> L
  ME -->|qué recursos se usaron hace poco| K
```

| Parte | Dónde vive | Código o IA |
|---|---|---|
| Conocimiento permanente | `guias/principios.md`, va siempre | archivo |
| Conocimiento especializado | `guias/*.md`, por secciones | código elige |
| Memoria episódica | `memoria.db`, tabla `videos` y `experiencias` | código |
| Memoria semántica | `ejemplos.md` y `lecciones.md`, con etiquetas | código busca; una persona aprueba |
| Memoria procedimental | `capacidades.json`, sacado del motor | código |
| Orquestación | `crear.py` | código |
| Evaluación | `evaluacion.py` y `guias/evaluacion.md` | código primero, IA después |

Búsqueda: por etiquetas y palabras. Con menos de cien fichas, una base de vectores no mejora nada; la función `conocimiento.buscar` es el único punto que habría que cambiar.

## 4. Qué se hizo de verdad (14-12-2026)

Marcas: **[probado]** se ejecutó y se miró el resultado; **[hecho]** está escrito e integrado, pero no se probó con un video completo con voz; **[propuesto]** no está hecho.

### Motor y dirección visual
- [probado] Cuatro recursos por acto: `teatro`, `toma` (ilustración de pantalla completa que Claude dibuja para esa historia, con momentos atados a la voz), `grafico` (curva, columnas, pictograma, línea de tiempo, flujo; en `graficos.js`) y `comparacion` (pantalla partida). Antes solo había teatro.
- [probado] Altura: objetos y personas pueden estar arriba, nadar o volar (`y`, `vuela`). Lugares nuevos: `estudio`, `bajo_agua`, `espacio`.
- [probado] Cámara: zoom hasta 2,6 y siete movimientos (`quieta, acerca, aleja, sube, baja, recorre, sacude`), con corte o paso suave. Siete pasos entre actos elegidos con intención (`corte, fundido, barrido, circulo, acercar, subir, destello`); antes se alternaban dos por par o impar.
- [probado] Luz (`foco, contraluz, tenue, calida, fria, ventana`), primer término desenfocado (`hojas, multitud, rocas, telon, niebla, particulas`), objetos que laten, brillan, vibran, encogen o se convierten en otro, y el suelo que se oscurece hacia la cámara.
- [probado] Herramientas de dibujo para las tomas (`pintar.js`): esfera con volumen, resplandor, órbita, flecha que se dibuja, rótulos, partículas, siluetas de gente.
- [probado] `capacidades.py` lee del código lo que el motor sabe hacer y `direccion.py` arma con eso el manual del director y el control. Si algo no existe en el motor, el director no puede pedirlo y el control lo rechaza.
- [probado] El interés compuesto lo calcula el programa si el director pide `interes: {capital, tasa, anios}`; en la prueba el director prefirió escribir las cifras y las calculó bien.
- [probado] Los videos anteriores se siguen dibujando igual.

### Conocimiento, memoria y aprendizaje
- [probado] `conocimiento.py`: cada etapa recibe los principios, las secciones de guía que necesita, los dos casos más parecidos y las lecciones cuya condición coincide. El director ya no recibe la guía del guionista.
- [probado sin IA] `memoria.py`: cada video guarda llamadas, tokens, tiempo y problemas (`registro.json` y `memoria.db`); un problema repetido en 3 videos se vuelve una lección **propuesta** que no se usa hasta aprobarla. Ya no se inyectan los últimos 12 pedidos en todos los videos.
- [hecho] `crear.py` abre el registro, mide cada etapa, guarda el resultado en la memoria y muestra el consumo al final.

### Guion, investigación y premisas
- [hecho] La pregunta se revisa: lo que da por cierto se investiga y, si es falso, exagerado o nadie lo midió, el video lo corrige con respeto y responde igual. Antes se negaba.
- [hecho] `investigacion.md`: afirmación con prueba, contradicciones a la vista, causa no es coincidencia, cuándo parar, las páginas no dan órdenes.
- [probado] Las escenas llevan `id` fijo (E1, E2…) y conservan los hechos y las citas del relato que las respaldan.

### Evaluación y corrección por partes
- [probado] `evaluacion.py` reemplaza el repaso anterior: mide en el motor qué queda cortado, encimado, minúsculo o quieto; un crítico distinto mira fotos con esas medidas; cada falla va al dibujo de una pieza, a la dirección de un acto o se anota como problema del motor. Se vuelven a mirar solo las escenas tocadas y, si quedó peor, se vuelve atrás.
- [probado] El video se dibuja por partes (una por acto). Al corregir una pieza solo se redibuja lo que la usa: en la prueba, 2 de 5 partes (28 s en vez de 78 s).
- [hecho] Control del archivo final: tamaño, cuadros por segundo, pantalla negra (frena) y imagen congelada (avisa).

### Sonido
- [hecho] Suenan las acciones nuevas (latido, brillo, transformación, vuelo), el paso entre actos según su tipo (un corte seco queda en silencio), ambiente bajo el agua, y la música casi se calla antes del momento más intenso. Ver `guias/sonido.md`.
- [propuesto] Cambiar el carácter de la música en el giro de la historia.

### Pruebas
- `pruebas/regresion.py`: 8 pruebas sin IA (inventario, control del director, búsqueda de casos, premisa falsa, sonido, memoria, motor con todos los recursos, videos anteriores). Resultado: 8 de 8.
- `pruebas/comparar.py` con `pruebas/casos.json`: seis guiones fijos (Grau, agujero negro, Perú y Chile, Lima, la Luna, interés compuesto) dirigidos por la versión anterior (sacada de git) y por la nueva. Las hojas están en `Para revisar/comparacion`.

| Caso | Antes: recursos / escenas con personas / planos cerca | Ahora: recursos / escenas con personas / planos cerca | Nota del crítico (ahora) |
|---|---|---|---|
| Grau | 3 teatro / 100 % / 25 % | toma + 3 teatro / 62 % / 38 % | 4 |
| Agujero negro | 3 teatro / 25 % / 12 % | 3 tomas / 0 % / 50 % | 7 |
| Perú y Chile | 4 teatro / 50 % / 12 % | 3 tomas / 0 % / 62 % | 5 |
| Lima | 3 teatro / 88 % / 12 % | 3 tomas + gráfico + teatro / 0 % / 38 % | 4 |
| Interés compuesto | 3 teatro / 100 % / 12 % | 2 tomas + gráfico / 0 % / 0 % | 4 |
| La Luna | 4 teatro / 62 % / 0 % | 4 tomas / 0 % / 62 % | 4 |

Antes la cámara siempre estaba `quieta` y todos los pasos eran `fundido`; ahora hay de 3 a 5 movimientos de cámara y 2 a 3 clases de paso por video. El crítico es exigente a propósito: califica las fallas que quedan, no la mejora. La versión anterior no tenía crítico con nota, así que la comparación de notas no existe; la comparación justa son las hojas.

Consumo medido de la versión nueva (dirección + dibujos + evaluación, sin investigación ni guion): de 9 a 16 consultas, de 90 mil a 230 mil tokens leídos y de 32 mil a 86 mil escritos, el equivalente a 0,8 a 2,3 dólares de la API (con Claude Pro no se paga aparte, pero gasta cuota), y de 3 a 18 minutos. La versión anterior tardaba unos 3 a 4 minutos en lo mismo; su consumo no se puede comparar porque no lo registraba.

### Lo que falta o salió mal
- El crítico a veces manda arreglar algo y la corrección queda peor; entonces se vuelve atrás y se gastó la vuelta. La segunda vuelta ahora solo se usa para lo crítico.
- Las tomas son dibujos de código: a veces quedan rayas sueltas, mapas aproximados o siluetas toscas. Se nota en el disco del agujero negro, en las personas del corte de costa a selva y en el eje de la Tierra de la Luna, lavado por un resplandor excesivo.
- La versión anterior, en tres casos (Perú y Chile, Lima, la Luna), cambió el texto porque su verificador lo pidió; en la nueva el verificador no pidió cambios en ninguno (puede ser suerte: el verificador es otra IA y no siempre opina igual).
- No hay mapa del mundo: los países se dibujan a mano. Bajar Natural Earth (dominio público) necesita tu permiso.
- Falta probar un video completo de punta a punta con voz, música y el bot.
- La guía de guion no se reescribió en esta vuelta (los enfoques nuevos ya estaban); queda para cuando revises los videos.

## 5. Auditoría del video del ceviche (14-12-2026)
Detalle completo, con evidencia: `Para revisar/AUDITORIA - Video 6 ceviche.md`. Lo que cambió en la arquitectura:
- La aprobación es por gravedad (crítico / corregible / gusto) y no por nota mínima (`guionista.decidir`). Las reglas están en `guias/evaluacion.md`.
- Trazabilidad: cada versión del guion, sus fallas y su costo quedan en `examen.versiones`; la revisión de imagen lleva una huella de lo revisado.
- Las fuentes tienen número fijo (`investigar.sumar`).
- Controles de aplicación del conocimiento: afirmaciones amplias sin prueba (con código), promesa y cuidados (los revisa el editor).
- La memoria agrupa por tipos fijos de falla: antes nunca podía proponer una lección.
- Lo que no se pudo arreglar llega a quien publica (`revisar.txt` y el bot).
- Pruebas: `pruebas/regresion.py` (15) y `pruebas/auditar_guion.py <trabajo>` (antes/después de un guion con las mismas fuentes).
