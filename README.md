# Preguntas Bíblicas – Sabiduría y Conocimiento

Preguntas bíblicas gratis: **1338 preguntas de los 66 libros**. Cada pregunta tiene una pista y el versículo de la Biblia.

- **Juegue en línea:** [biblialivre.app.br/preguntas-biblicas](https://www.biblialivre.app.br/preguntas-biblicas/)
- **Gratis, sin anuncios y sin registro.**
- **Texto bíblico:** Reina-Valera 1909 (ortografía actualizada), una Biblia en español de dominio público. Solo se actualizó la ortografía del texto de 1909 (por ejemplo, «fué» pasó a «fue»); las palabras y el sentido no cambiaron. Proyecto: [reina-valera-1909-ortografia-actualizada](https://github.com/RomuloCSR/reina-valera-1909-ortografia-actualizada) (texto original en [ebible.org](https://ebible.org/find/details.php?id=spaRV1909)).

## Cómo se hizo

Las preguntas se escribieron primero en portugués para el [Quiz Bíblico](https://www.biblialivre.app.br/quiz-biblico/) (código: [quiz-biblico-arc1911](https://github.com/RomuloCSR/quiz-biblico-arc1911)). Se tradujeron al español neutro con ayuda de IA, se compararon con los versículos de la Reina-Valera 1909 y las revisó un segundo modelo de IA.

## Archivos

Todo lo que el proyecto necesita está en este repositorio; no se lee nada de otras carpetas.

| Carpeta | Qué contiene |
|---|---|
| [dados/preguntas-es](dados/preguntas-es) | las preguntas, un archivo JSON por libro (01-GEN a 66-REV) |
| [fontes](fontes) | las fuentes que lee el generador: el texto Reina-Valera 1909 con ortografía actualizada (dominio público) y las listas de los sitios en portugués e inglés. Vea [fontes/LEIA-ME.md](fontes/LEIA-ME.md) |
| [site/preguntas-biblicas](site/preguntas-biblicas) | el sitio listo (HTML, CSS y JavaScript estáticos) |
| [scripts](scripts) | el generador del sitio y las pruebas |
| [assets](assets) | estilos, scripts e íconos |

## Para desarrolladores

Requisitos: Python 3 (sin bibliotecas extra) y, para la prueba en el navegador, Node.js con Microsoft Edge o Chrome.
Ejecute los comandos dentro de la carpeta del repositorio:

| Paso | Comando | Qué hace |
|---|---|---|
| 1 | `python3 -B scripts/checar_traducao.py 01-GEN 02-EXO ...` | revisa las preguntas de los libros indicados (debe dar `erros=0`) |
| 2 | `python3 -B scripts/gerar_site.py` | genera el sitio en `site/preguntas-biblicas/` |
| 3 | `python3 -B scripts/verificar_site.py` | revisa todo el sitio sin internet (debe dar `PASSOU`) |
| 4 | `node scripts/teste_navegador.js` | prueba el sitio en el navegador (0 errores de JavaScript) |
| 5 | `python3 -B scripts/fazer_zip.py` | crea el zip para subir al servidor (en `_docs/`) |

Para cambiar una pregunta: edite el archivo del libro en `dados/preguntas-es/`, y repita los pasos 1 a 5.
Los nombres de algunos scripts y carpetas están en portugués (`dados` = datos, `fontes` = fuentes), porque el proyecto nació del Quiz Bíblico.

## ¿Encontró un error?

Avísenos en la pestaña [Issues](https://github.com/RomuloCSR/preguntas-biblicas/issues). Escriba el libro, la pregunta y lo que está mal.

## Licencia

El código y las preguntas están bajo la [GNU GPL v3](LICENSE). Los versículos son de un texto de dominio público.

## Apps

Las apps tienen las mismas preguntas, funcionan sin internet y no tienen anuncios. Descárguelas en el [sitio](https://www.biblialivre.app.br/preguntas-biblicas/) o en GitHub:

- **Android (celular):** [GitHub](https://github.com/RomuloCSR/preguntas-biblicas-celular-android-apk)
- **Windows (computadora):** [GitHub](https://github.com/RomuloCSR/preguntas-biblicas-windows-app)
- **Linux (computadora):** [GitHub](https://github.com/RomuloCSR/preguntas-biblicas-linux-app)

## Otros proyectos

- **Quiz Bíblico** (portugués): [sitio](https://www.biblialivre.app.br/quiz-biblico/)
- **Bible Quiz** (inglés): [sitio](https://www.biblialivre.app.br/bible-quiz/), [GitHub](https://github.com/RomuloCSR/bible-quiz)
- **Bíblia Traduzida** (portugués, dominio público): [sitio](https://www.biblialivre.app.br/biblia-traduzida/), [GitHub](https://github.com/RomuloCSR/biblia-traduzida)
- **Bíblia Almeida ARC-1911** (portugués): [sitio](https://www.biblialivre.app.br/biblia-almeida-arc-1911/)

Todo para la honra y la gloria de Dios.
