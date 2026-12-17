# Creador de videos con IA

Convierte una idea escrita en Telegram en un video vertical de unos 45 segundos, listo para redes sociales. La aplicación investiga el tema, escribe un guion con fuentes citadas, graba la voz, elige la música y anima la historia con personajes. No hace falta saber editar: **una idea, un botón, un video.**

Detrás hay una cadena de varios modelos de IA (Gemini y, si está disponible, Claude) con control de calidad propio: las cifras se revisan contra su fuente, un lector de prueba que no conoce el tema marca lo que no se entiende, y un crítico revisa las imágenes antes de entregar. Hoy está afinada para la actualidad y la historia del Perú.

> **Tú:** 300 figuras nuevas en Nazca descubiertas con inteligencia artificial
>
> **Bot:** *(unos 11 minutos después)* tu video, el texto para publicar y un botón para cambiar algo

## Qué hace

1. **Entiende la idea.** Detecta si es historia, noticia, opinión u otra cosa, y puede combinar varias.
2. **Investiga.** Busca en noticias, libros, estudios, datos oficiales y Wikipedia.
3. **Escribe el guion.** Cada dato cita su fuente y las cifras se revisan contra ella. Después, un "lector de prueba" que no conoce el tema avisa qué no se entiende, y se corrige antes de grabar.
4. **Graba la voz y compone la música** según el tema.
5. **Actúa la historia.** Títeres de papel la representan en su escenario. Claude escribe y dirige; después mira fotos del resultado y corrige lo que se ve mal.
6. **Entrega el archivo.** Tú lo revisas y lo subes: la aplicación no publica nada por su cuenta.

Después puedes pedir cambios con tus palabras: "otra música", "otros colores" o "más corto".

**La inteligencia artificial se equivoca.** Revisa los datos antes de publicar.

## Qué necesitas

- Una PC con Windows 10 u 11 e internet, encendida mientras uses el bot.
- Una clave gratuita de [Gemini](https://aistudio.google.com/app/apikey).
- Una clave gratuita de [Pixabay](https://pixabay.com/api/docs/).
- Una cuenta de Telegram.
- Opcional: [Claude Code](https://claude.com/claude-code) con tu sesión iniciada, para escribir y dirigir mejor las historias. Gasta del límite de tu plan. Sin él, las escribe Gemini.

## Instalación

1. En esta página, toca **Code → Download ZIP** y descomprime la carpeta.
2. Abre `Instalar.bat`. Te muestra qué falta y pregunta antes de instalar.
3. Abre `Crear Video.bat` y guarda tus claves de Gemini y Pixabay.

## Conectar Telegram

1. En Telegram, busca **@BotFather**, escríbele `/newbot` y sigue sus pasos. Te dará una clave.
2. Abre `Encender Bot.bat` y pega la clave. No se ve nada al pegarla; es normal.
3. Envíale a tu bot el código de 6 números que aparece en la ventana.
4. Para sumar a otra persona, escríbele `/invitar` y pásale el código nuevo.

El bot es privado: solo responde a quienes usaron un código.

## Límites

- La capa gratuita de Gemini tiene un tope diario, sobre todo para la voz. Nos alcanzó para unos 10 videos al día, pero puede cambiar.
- Cada video demora entre 11 y 14 minutos. Cambiar solo la música tarda menos de un minuto.
- El primer video demora un poco más, porque descarga el modelo que ubica cada palabra para los subtítulos.
- `Crear Video.bat` todavía crea los videos con el estilo anterior, de clips de archivo. El estilo animado está en el bot.

## Tus claves

Se guardan solo en tu PC, en `MoneyPrinterTurbo\config.toml` y `modo_facil\telegram.json`. El archivo `.gitignore` evita que se suban a GitHub. No las envíes por chat ni las muestres en capturas.

## Cómo está hecho

| Archivo | Qué hace |
|---|---|
| `modo_facil/bot.py` | Conversa por Telegram y ordena los pedidos |
| `modo_facil/nuevo.py` | Conecta el bot con el motor de animaciones |
| `modo_facil/pantalla.py` | Pantalla de la PC, donde se guardan las claves |
| `animaciones/crear.py` | Dirige todo el proceso de un video |
| `animaciones/cerebro.py` | Entiende la idea, investiga y escribe el guion |
| `animaciones/voz.py` y `musica.py` | Graban la voz, componen la música y las mezclan |
| `cerebro/` | Las guías y la biblioteca de la app: cómo investigar, contar y animar. [Léelas aquí](cerebro/README.md) |
| `animaciones/investigar.py` | Divide la pregunta, investiga cada parte en internet y comprueba los datos |
| `animaciones/biblioteca.py` | Recuerda las páginas leídas y las encuentra por significado |
| `animaciones/sonido.py` | Mezcla voz, música, ambiente y efectos, y deja todos los videos al mismo volumen |
| `animaciones/pistas.py` | Elige la música según tema, emoción y energía. Para sumar canciones: [musica](musica/README.md) |
| `animaciones/calidad.py` | Revisa el video terminado; si no cumple, no se entrega |
| `animaciones/guionista.py` | Entiende la respuesta, elige la idea y el enfoque, escribe el guion y lo pone a prueba |
| `animaciones/cuento.py` | Convierte el guion en escenas y dirige a los personajes |
| `animaciones/personajes.js`, `lugares.js`, `objetos.js` | El elenco, los escenarios y la utilería |
| `animaciones/cuento.js` | Hace actuar a los personajes al ritmo de la voz |
| `animaciones/medida.py` | Consulta a Claude y dibuja escenas del estilo anterior |
| `animaciones/plantillas.js` y `motor.js` | Estilo anterior, que queda de respaldo |
| `animaciones/render.py` | Convierte la animación en video |

Para elegir qué información usar, el programa convierte la idea y cada párrafo en **vectores**: listas de números que representan su significado. Así encuentra los párrafos relacionados aunque usen otras palabras, y el guion se escribe solo con ellos. Esa técnica se llama **RAG**.

También puedes crear un video sin Telegram, desde la carpeta `animaciones`:

```powershell
..\MoneyPrinterTurbo\.venv\Scripts\python.exe crear.py "La historia de Miguel Grau"
```

## Revisar que nada se rompió

- `python pruebas/regresion.py`: 8 pruebas rápidas, sin IA.
- `python pruebas/comparar.py nuevo [temas]`: dirige seis guiones fijos y deja fotos en `Para revisar/comparacion`.
- `python animaciones/capacidades.py`: vuelve a leer lo que el motor sabe dibujar.
- `python animaciones/memoria.py`: muestra lo que la app recuerda y las lecciones propuestas.

Cómo está pensado todo: `cerebro/ARQUITECTURA.md`.

## Créditos

Usa como base [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo), de Harry, con licencia MIT. `Instalar.bat` lo descarga de su página oficial.

Las banderas son de [flag-icons](https://github.com/lipis/flag-icons), también con licencia MIT.
