# Guía de sonido

Cómo suena la app. La meta es que todos los videos parezcan del mismo autor, sea cual sea el tema.

## Los números

Están en [`cerebro/sonido.json`](../sonido.json) y valen para todos los videos. Cámbialos ahí, no en el código.

| Regla | Valor |
|---|---|
| Volumen del video terminado | -16 LUFS, con un margen de 0,5 |
| Pico máximo | -1 dBTP |
| Voz por encima de la música | 10 dB como mínimo |
| Entrada y salida de la música | 0,6 s y 1,4 s |
| Silencio permitido | menos de 1,2 s |
| Desfase de la voz | hasta 0,06 s |

Se miden en el archivo final. Si no cumple, se rehace una vez; si vuelve a fallar, no se entrega.

## Qué hace iguales a todos

- La misma voz, con las frases emparejadas.
- La música baja antes de cada frase y sube en las pausas.
- Cada efecto tiene un nivel fijo respecto a la voz.
- Las mismas tres notas cierran cada video.

## Qué suena y cuándo

Todo sale del mismo reloj que el dibujo (`sonido.relojes`), así que nunca se adelanta ni se atrasa.

| Momento | Sonido |
|---|---|
| Cambia el acto con fundido, barrido, círculo, acercar o subir | un soplo suave |
| Cambia el acto con corte seco | nada: el silencio también marca |
| Cambia el acto con destello | un golpe |
| Algo late, brilla, se convierte, vuela | latido, campana, pop, soplo |
| Cañonazo, caída, hundimiento, mazo, papeles, monedas | su efecto, ya conocido |
| Mar, costa, bajo el agua, sierra, desierto, lluvia | un ambiente muy bajo |
| El momento más fuerte | la música se retira antes; si es muy intenso, casi hasta el silencio |

Nunca dos efectos encima ni más de tres en una misma frase. Lo que no está en esta tabla no suena.

Pendiente: que la música cambie de carácter en el giro de la historia (hoy cambia su energía frase por frase, pero es la misma pieza).

## Cómo se elige la música

Esta parte la lee la IA cuando clasifica el video.

<!-- INICIO -->
- Piensa en lo que SIENTE quien lo ve, no en palabras sueltas: una historia de guerra puede ser triste; una noticia puede indignar.
- Si alguien muere o sufre, la emoción principal nunca es humor ni alegría, aunque el resto sea ligero: la misma música suena en todo el video.
- La energía es la del relato, no la del tema: una batalla contada como recuerdo es calmada.
- La frase clave es donde cambia la historia. Ahí la música respira un instante antes.
<!-- FIN -->
