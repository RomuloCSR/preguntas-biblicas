# Preguntas Bíblicas – Sabiduría y Conocimiento

Preguntas bíblicas gratis: **1338 preguntas de los 66 libros**. Cada pregunta tiene una pista y el versículo de la Biblia.

- **Juegue en línea:** [biblialivre.app.br/preguntas-biblicas](https://www.biblialivre.app.br/preguntas-biblicas/)
- **Gratis, sin anuncios y sin registro.**
- **Texto bíblico:** Reina-Valera 1909, una Biblia en español de dominio público ([ebible.org](https://ebible.org/find/details.php?id=spaRV1909)). Los versículos se copian palabra por palabra, sin cambiar nada.

## Cómo se hizo

Las preguntas se escribieron primero en portugués para el [Quiz Bíblico](https://www.biblialivre.app.br/quiz-biblico/) (código: [quiz-biblico-arc1911](https://github.com/RomuloCSR/quiz-biblico-arc1911)). Se tradujeron al español neutro con ayuda de IA, se compararon con los versículos de la Reina-Valera 1909 y las revisó un segundo modelo de IA.

## Archivos

Todo lo que el proyecto necesita está en este repositorio; no se lee nada de otras carpetas.

| Carpeta | Qué contiene |
|---|---|
| [dados/preguntas-es](dados/preguntas-es) | las preguntas, un archivo JSON por libro (01-GEN a 66-REV) |
| [fontes](fontes) | las fuentes que lee el generador: el texto Reina-Valera 1909 (dominio público) y las listas de los sitios en portugués e inglés. Vea [fontes/LEIA-ME.md](fontes/LEIA-ME.md) |
| [site/preguntas-biblicas](site/preguntas-biblicas) | el sitio listo (HTML, CSS y JavaScript estáticos) |
| [scripts](scripts) | el generador del sitio y las pruebas |
| [assets](assets) | estilos, scripts e íconos |

## ¿Encontró un error?

Avísenos en la pestaña [Issues](https://github.com/RomuloCSR/preguntas-biblicas/issues). Escriba el libro, la pregunta y lo que está mal.

## Licencia

El código y las preguntas están bajo la [GNU GPL v3](LICENSE). Los versículos son de un texto de dominio público.

## Otros proyectos

- **Quiz Bíblico** (portugués): [sitio](https://www.biblialivre.app.br/quiz-biblico/)
- **Bible Quiz** (inglés): [sitio](https://www.biblialivre.app.br/bible-quiz/), [GitHub](https://github.com/RomuloCSR/bible-quiz)
- **Bíblia Traduzida** (portugués, dominio público): [sitio](https://www.biblialivre.app.br/biblia-traduzida/), [GitHub](https://github.com/RomuloCSR/biblia-traduzida)
- **Bíblia Almeida ARC-1911** (portugués): [sitio](https://www.biblialivre.app.br/biblia-almeida-arc-1911/)

Todo para la honra y la gloria de Dios.
