#!/usr/bin/env python3
"""Gera o site estático Preguntas Bíblicas (versão em espanhol do quiz-biblico) em site/preguntas-biblicas/.

Mesmo desenho, telas, cores, JS e comportamento do bible-quiz, com texto em espanhol neutro ("usted").
Fontes:
  fontes/pt-br/livros/NN-XXX.json                    as 1.338 perguntas pt-BR (id e versículo: ordem e referência)
  dados/preguntas-es/NN-XXX.json                     tradução: question, options, correct, lesson (+ ref, note)
  fontes/rv1909-actualizada/...vpl.txt                texto bíblico Reina-Valera 1909, ortografía actualizada (versículos copiados como estão)
  fontes/pt-br/livros.js                             pastas do site em português (hreflang pt-BR)
  fontes/en/livros.js                                pastas do site em inglês, bible-quiz (hreflang en)
  (fontes/LEIA-ME.md diz de onde veio cada arquivo de fontes/)
  assets/                                            css, js e ícones
Seção "Descargue Preguntas Bíblicas gratis" (3 botões: Android, Windows, Linux) só no início e no Acerca de
(apps 1.0 publicados, dono, 10/12/2026). A resposta certa nunca vai para o HTML;
no arquivo de dados ela vai codificada (campo "c").

Uso (WSL):  python3 scripts/gerar_site.py
"""
import glob
import html
import json
import os
import re
import shutil
import sys

from livros_es import slug
from rv1909 import POR_CODIGO, RAIZ, ler_rv, texto_site

JSONS = os.path.join(RAIZ, "fontes", "pt-br", "livros")
PT_LIVROS = os.path.join(RAIZ, "fontes", "pt-br", "livros.js")
EN_LIVROS = os.path.join(RAIZ, "fontes", "en", "livros.js")
ES = os.path.join(RAIZ, "dados", "preguntas-es")
ASSETS = os.path.join(RAIZ, "assets")
PASTA = "preguntas-biblicas"
SAIDA = os.path.join(RAIZ, "site", PASTA)

BASE = "https://www.biblialivre.app.br/preguntas-biblicas/"
RAIZ_WEB = "/preguntas-biblicas/"  # usado só na página 404 (aberta em qualquer pasta)
PT = "https://www.biblialivre.app.br/quiz-biblico/"
EN = "https://www.biblialivre.app.br/bible-quiz/"
GITHUB = "https://github.com/RomuloCSR"  # rodapé: todos os projetos (padrão dos sites)
REPO = "https://github.com/RomuloCSR/preguntas-biblicas"  # Acerca de: o projeto deste site (dono, 09/12)
ISSUES = "https://github.com/RomuloCSR/preguntas-biblicas/issues"
PAYPAL = "rocosari@gmail.com"
RV_INFO = "Reina-Valera 1909 (ortografía actualizada), una Biblia en español de dominio público"
RV_PROJ = "https://github.com/RomuloCSR/reina-valera-1909-ortografia-actualizada"  # versão 1.1 (09/12/2026)
# Botões de download dos apps, mesma forma do bible-quiz (dono, 10/12/2026)
BAIXAR = [
    ("Android", "archivo .apk", "https://github.com/RomuloCSR/preguntas-biblicas-celular-android-apk/releases/latest/download/PreguntasBiblicas.apk"),
    ("Windows", "archivo .zip", "https://github.com/RomuloCSR/preguntas-biblicas-windows-app/releases/latest/download/PreguntasBiblicas-Windows.zip"),
    ("Linux", "archivo .tar.gz", "https://github.com/RomuloCSR/preguntas-biblicas-linux-app/releases/latest/download/PreguntasBiblicas-Linux.tar.gz"),
]
RE_REF = re.compile(r"^(.+) (\d+:[\d\-]+)$")
E = html.escape
V = "20261209-v11"  # versão de cache do CSS e do JS: trocar a cada mudança neles


def milhar(n):
    """Espanhol: números de 4 dígitos sem separador (1338); acima disso, ponto (12.345)."""
    return str(n) if n < 10000 else f"{n:,}".replace(",", ".")


def plural(n, um, varios):
    return f"{milhar(n)} {um if n == 1 else varios}"


def codigo_certo(qid, indice):
    """Mesma conta do quiz.js (indiceCerto), ao contrário."""
    return (indice + sum(ord(c) for c in qid) % 3) % 3


def ler_slugs(caminho):
    txt = open(caminho, encoding="utf-8").read()
    meta = json.loads(re.search(r"QUIZ\.livros = (\[.*\]);", txt).group(1))
    return {m["n"]: m["s"] for m in meta}


def pt_url_livro(s):
    return f"{PT}{s}/quiz-de-{s}.html"


def en_url_livro(s):
    return f"{EN}{s}/{s}-quiz.html"


def ler_livros(rv):
    arquivos = sorted(glob.glob(os.path.join(JSONS, "[0-9][0-9]-*.json")))
    if len(arquivos) != 66:
        sys.exit(f"esperava 66 arquivos em {JSONS}, achei {len(arquivos)}")
    livros, ids, ajustes = [], set(), []
    for caminho in arquivos:
        base = os.path.basename(caminho)
        n, cod, vpl, nome, refnome = POR_CODIGO[base[3:6]]
        if n != int(base[:2]):
            sys.exit("ordem dos livros: " + base)
        fonte = json.load(open(caminho, encoding="utf-8"))
        es = json.load(open(os.path.join(ES, base), encoding="utf-8"))
        if [q["id"] for q in es] != [q["id"] for q in fonte]:
            sys.exit(f"{base}: ids da tradução diferentes da fonte")
        lista, caps = [], set()
        for qf, q in zip(fonte, es):
            if q["id"] in ids:
                sys.exit("id repetido: " + q["id"])
            ids.add(q["id"])
            if len(q["options"]) != 3 or q["correct"] not in ("A", "B", "C"):
                sys.exit("pergunta ruim: " + q["id"])
            pt_cv = RE_REF.match(qf["versiculo"].replace("–", "-")).group(2)
            ref = q.get("ref") or f"{refnome} {pt_cv}"
            if not ref.startswith(refnome + " "):
                sys.exit(f"ref de outro livro: {q['id']} {ref}")
            cv = ref[len(refnome) + 1:]
            texto = texto_site(rv, vpl, cv)
            if not texto:  # a Pista nunca pode ficar vazia (dono, 09/12)
                sys.exit(f"ref sem texto RV1909: {q['id']} {ref}")
            caps.add(int(cv.split(":")[0]))
            if q.get("ref") and cv != pt_cv:
                ajustes.append((q["id"], f"numeração: ARC {qf['versiculo']} = RV1909 {ref}"))
            if q.get("note"):
                ajustes.append((q["id"], q["note"]))
            lista.append({
                "id": q["id"], "p": q["question"], "o": q["options"],
                "c": codigo_certo(q["id"], "ABC".index(q["correct"])),
                "d": f"Pista: lea {ref}", "v": ref, "t": texto, "a": q["lesson"],
            })
        livros.append({"n": n, "nome": nome, "s": slug(nome), "t": "AT" if n <= 39 else "NT",
                       "q": len(lista), "perguntas": lista, "caps": sorted(caps)})
    return livros, ajustes


def pag_livro(l):
    return f"preguntas-de-{l['s']}.html"


# ---------------------------------------------------------------- partes comuns

def cabeca(titulo, desc, url, pre, alternos=None, tipo="website", indexar=True):
    """alternos: (url pt-BR, url en) da página equivalente no quiz-biblico e no bible-quiz, para o hreflang."""
    if len(titulo) > 50 or len(desc) > 70:
        sys.exit(f"título/descrição longos: {titulo!r} {desc!r}")
    alt = ""
    if alternos:
        alt = (f'<link rel="alternate" hreflang="es" href="{url}">\n'
               f'<link rel="alternate" hreflang="pt-BR" href="{alternos[0]}">\n'
               f'<link rel="alternate" hreflang="en" href="{alternos[1]}">\n')
    canon = f'<link rel="canonical" href="{url}">\n' if indexar else '<meta name="robots" content="noindex">\n'
    return (
        '<!DOCTYPE html>\n<html lang="es" data-cor="padrao" data-modo="claro">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        f"<title>{E(titulo)}</title>\n"
        f'<meta name="description" content="{E(desc)}">\n'
        + canon + alt +
        f'<meta property="og:type" content="{tipo}">\n'
        '<meta property="og:locale" content="es_LA">\n'
        '<meta property="og:site_name" content="Preguntas Bíblicas">\n'
        f'<meta property="og:title" content="{E(titulo)}">\n'
        f'<meta property="og:description" content="{E(desc)}">\n'
        f'<meta property="og:url" content="{url}">\n'
        f'<meta property="og:image" content="{BASE}imagens/icone.png">\n'
        '<meta name="theme-color" content="#2C3E50">\n'
        f'<link rel="icon" href="{pre}imagens/icone.svg" type="image/svg+xml">\n'
        f'<link rel="icon" href="{pre}imagens/icone.png" type="image/png">\n'
        f'<link rel="stylesheet" href="{pre}css/estilo.css?v={V}">\n'
        f'<script src="{pre}js/tema.js?v={V}"></script>\n'
        f'<script src="{pre}js/relogio.js?v={V}" defer></script>\n'
        "</head>\n"
    )


CASA = ('<svg class="simbolo" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2.6 1.9 11.1a1.1 1.1 0 0 0 1.4 1.7l.9-.8V20a1.4 1.4 0 0 0 1.4 1.4h4.3v-6.2h4.2v6.2h4.3a1.4 1.4 0 0 0 1.4-1.4v-8l.9.8a1.1 1.1 0 0 0 1.4-1.7Z"/></svg>')


def topo(pre, pt_url):
    """Barra de data e hora, banner roxo (leva à mesma página em português) e o cabeçalho do quiz."""
    return (
        '<a class="pular" href="#conteudo">Saltar al contenido</a>\n'
        '<div id="data-hora" class="data-hora" aria-live="off"></div>\n'
        f'<a class="banner-arc" href="{pt_url}" hreflang="pt-BR">En portugués: '
        "<strong>Quiz Bíblico</strong>, las mismas preguntas de los 66 libros. Jugar &rarr;</a>\n"
        '<header class="topo">\n'
        f'<a class="botao icone" id="btnInicio" href="{pre}index.html" aria-label="Inicio" title="Inicio">{CASA}</a>\n'
        '<div class="info">\n<p class="marca">Preguntas Bíblicas</p>\n'
        '<p class="edicao"><span class="junto">Texto bíblico: Reina-Valera 1909 (ortografía actualizada)</span> · <span class="junto">Dominio público</span></p>\n'
        '<p class="onde" id="onde">Sabiduría y Conocimiento</p>\n</div>\n'
        '<button type="button" class="icone js-so" id="btnCor" title="Color: Predeterminado, Azul, Vino o Verde" '
        'aria-label="Cambiar el color"><span class="amostra" aria-hidden="true"></span></button>\n'
        '<button type="button" class="icone js-so" id="btnTema" aria-label="Modo oscuro" title="Modo claro u oscuro"></button>\n'
        f'<a class="botao icone sobre" id="btnSobre" href="{pre}acerca-de.html" aria-label="Acerca de" title="Acerca de">?</a>\n'
        "</header>\n"
    )


def rodape(pre, scripts):
    js = "".join(f'<script src="{pre}{s}?v={V}"></script>\n' for s in scripts)
    return (
        '<div id="aviso-copiado" class="aviso-flutuante" role="status" aria-live="polite" hidden></div>\n'
        '<footer class="rodape-site">\n'
        f'<p><a class="botao" href="{GITHUB}" target="_blank" rel="noopener noreferrer">'
        'Vea todos los proyectos en GitHub (código abierto, para que usted lo compruebe) <span aria-hidden="true">↗</span></a></p>\n'
        '<p class="rodape-aberto">Proyecto abierto: github.com/RomuloCSR</p>\n'
        f'<p class="rodape-aberto">Donativos voluntarios al ministerio por PayPal: {PAYPAL}</p>\n'
        f'<p><a class="botao contorno" href="{pre}politica-de-privacidad.html">Política de privacidad</a></p>\n'
        "</footer>\n"
        f"{js}</body>\n</html>\n"
    )


def baixar(idt):
    botoes = "".join(
        f'<li><a class="botao" href="{u}" rel="noopener">{n}<small>{E(sub)}</small></a></li>\n'
        for n, sub, u in BAIXAR
    )
    return (
        f'<section class="bloco" aria-labelledby="{idt}">\n'
        f'<h2 id="{idt}">Descargue Preguntas Bíblicas gratis</h2>\n'
        "<p>Las apps tienen las mismas preguntas, funcionan sin internet y no tienen anuncios.</p>\n"
        f'<ul class="baixar-apps">\n{botoes}</ul>\n'
        '<p class="nota-pequena">Android: descargue el archivo .apk y tóquelo para instalar.</p>\n'
        "</section>\n"
    )


SEM_JS = ('<noscript><p class="aviso sem-js">Para jugar, active JavaScript en su navegador. '
          "La lista de libros está abajo.</p></noscript>\n")

TELA_QUIZ = """<section id="telaQuiz" class="tela" hidden aria-labelledby="pergunta">
<div class="indicador">
<span id="indicador" class="chip">General · 1 de 1</span>
<span id="placar" class="chip placar">Aciertos: 0 de 0</span>
</div>
<p id="aviso" class="aviso" hidden></p>
<p id="livroDaPergunta" class="livro-da-pergunta" hidden></p>
<h1 id="pergunta" class="pergunta" tabindex="-1">Pregunta</h1>
<div class="opcoes" id="opcoes" role="group" aria-label="Respuestas"></div>
<button type="button" class="botao contorno dica" id="btnDica" aria-expanded="false" aria-controls="caixaDica">&#128161; <span id="textoDica">Pista</span></button>
<div id="caixaDica" class="caixa versiculo" hidden>
<p class="ref" id="dicaRef"></p>
<p class="verso" id="dicaTexto"></p>
<p class="nota">La pista no es la respuesta y no quita puntos.</p>
</div>
<div id="resultado" class="resultado" hidden>
<p id="veredito" class="veredito" role="status" tabindex="-1"></p>
<div class="caixa versiculo">
<p class="ref" id="respRef"></p>
<p class="verso" id="respTexto"></p>
</div>
<div class="caixa aprendizado">
<p class="ref">Aprendizaje</p>
<p id="respAprendizado"></p>
</div>
</div>
</section>
<section id="telaFim" class="tela fim" hidden aria-labelledby="fimTitulo">
<h1 id="fimTitulo" class="titulo-grande" tabindex="-1">Resultado</h1>
<p class="fim-modo" id="fimModo"></p>
<p class="fim-numero"><span id="fimAcertos">0</span><span class="fim-de"> de <span id="fimTotal">0</span></span></p>
<p class="fim-frase" id="fimFrase"></p>
<p class="fim-msg" id="fimMsg"></p>
<div class="desafio">
<p id="fimDesafio">Próximo desafío</p>
<button type="button" class="botao grande" id="btnDesafio">Acepte el desafío &#8250;</button>
</div>
<div class="fim-acoes">
<button type="button" class="botao grande contorno" id="btnDeNovo">Jugar de nuevo &#8635;</button>
<a class="botao grande contorno" id="btnOutro" href="#inicio">Volver al inicio</a>
</div>
</section>
"""

BASE_FIXA = """<div class="base-fixa">
<div class="barra-proxima" id="barraProxima" hidden>
<button type="button" class="botao grande" id="btnProxima">Siguiente pregunta &#8250;</button>
</div>
</div>
"""

INDICAR = '<button type="button" class="botao contorno indicar js-indicar js-so">&#128228; Compartir</button>\n'


# ---------------------------------------------------------------- páginas

def pagina_inicio(livros, total):
    pre = ""
    n_at = sum(l["q"] for l in livros if l["t"] == "AT")
    n_nt = total - n_at

    def lista(t):
        return "".join(
            f'<a class="livro" href="{l["s"]}/{pag_livro(l)}#quiz"><span class="livro-nome">{E(l["nome"])}</span>'
            f'<span class="livro-qtd">{plural(l["q"], "pregunta", "preguntas")}</span>'
            f'<span class="livro-feito" data-num="{l["n"]}" hidden></span></a>\n'
            for l in livros if l["t"] == t
        )
    desc = f"Preguntas Bíblicas gratis: {milhar(total)} preguntas de los 66 libros, con pista."
    if len(desc) > 70:
        desc = f"{milhar(total)} preguntas bíblicas de los 66 libros, con pista y versículo."
    return (
        cabeca("Preguntas Bíblicas | Sabiduría y Conocimiento", desc, BASE, pre, (PT, EN))
        + "<body>\n" + topo(pre, PT)
        + '<main id="conteudo" tabindex="-1">\n'
        + '<section id="telaInicio" class="tela" aria-labelledby="tituloInicio">\n'
        + '<h1 id="tituloInicio" class="titulo-grande">Preguntas Bíblicas</h1>\n'
        + '<p class="explica">Responda preguntas al azar. Cada una tiene tres opciones, y una es correcta. Si tiene dudas, toque la pista y lea el versículo.</p>\n'
        + SEM_JS
        + '<div class="modos">\n'
        + f'<a class="modo" href="#quiz/geral"><span class="modo-nome">General</span><span class="modo-sub">Toda la Biblia · {plural(total, "pregunta", "preguntas")}</span></a>\n'
        + f'<a class="modo" href="#quiz/at"><span class="modo-nome">Antiguo Testamento</span><span class="modo-sub">Génesis a Malaquías · {plural(n_at, "pregunta", "preguntas")}</span></a>\n'
        + f'<a class="modo" href="#quiz/nt"><span class="modo-nome">Nuevo Testamento</span><span class="modo-sub">Mateo a Apocalipsis · {plural(n_nt, "pregunta", "preguntas")}</span></a>\n'
        + '<a class="modo contorno" href="#livros"><span class="modo-nome">Por libro</span><span class="modo-sub">Elija uno de los 66 libros</span></a>\n'
        + "</div>\n" + INDICAR
        + '<section class="bloco" aria-labelledby="t-passatempo">\n'
        + '<h2 id="t-passatempo">Preguntas Bíblicas: Sabiduría y Conocimiento</h2>\n'
        + f"<p>Las {milhar(total)} preguntas de los 66 libros de la Biblia ayudan a crecer en conocimiento y animan a leer la Biblia. "
        + f"Los versículos son de la {RV_INFO}.</p>\n"
        + "<p>Cada pregunta tiene 3 respuestas y una es correcta. Después de responder, usted ve el versículo y un aprendizaje. "
        + "Su progreso se guarda solo en este dispositivo.</p>\n"
        + "<p>Gratis, sin anuncios y sin registro.</p>\n"
        + "</section>\n"
        + baixar("t-baixar")
        + "</section>\n"
        + '<section id="telaLivros" class="tela" aria-labelledby="tituloLivros">\n'
        + '<h2 id="tituloLivros" class="titulo-grande">Por libro</h2>\n'
        + '<p class="explica">Toque un libro para comenzar.</p>\n'
        + f'<h2 class="secao">Antiguo Testamento <span class="secao-qtd">39 libros</span></h2>\n<div class="livros">\n{lista("AT")}</div>\n'
        + f'<h2 class="secao">Nuevo Testamento <span class="secao-qtd">27 libros</span></h2>\n<div class="livros">\n{lista("NT")}</div>\n'
        + "</section>\n"
        + TELA_QUIZ + "</main>\n" + BASE_FIXA
        + rodape(pre, ["dados/livros.js", "dados/todas.js", "js/sorteio.js", "js/quiz.js"])
    )


def pagina_livro(l, pt_slug, en_slug):
    pre = "../"
    nome, n = l["nome"], l["q"]
    url = f"{BASE}{l['s']}/{pag_livro(l)}"
    pt_url = pt_url_livro(pt_slug)
    titulo = f"Preguntas de {nome} | Preguntas Bíblicas"
    if len(titulo) > 50:
        titulo = f"Preguntas de {nome} | Biblia"
    pn = plural(n, "pregunta", "preguntas")
    desc = f"{nome}: {pn} bíblicas con pista y el versículo para leer."
    if len(desc) > 70:
        desc = f"{nome}: {pn} bíblicas con pista y el versículo."
    if len(desc) > 70:
        desc = f"{nome}: {pn} con pista y el versículo."
    caps = ", ".join(str(c) for c in l["caps"])
    um_cap = len(l["caps"]) == 1
    return (
        cabeca(titulo, desc, url, pre, (pt_url, en_url_livro(en_slug)))
        + f'<body data-livro="{l["n"]}">\n' + topo(pre, pt_url)
        + '<main id="conteudo" tabindex="-1">\n'
        + '<section id="telaInicio" class="tela" aria-labelledby="tituloInicio">\n'
        + f'<h1 id="tituloInicio" class="titulo-grande">Preguntas de {E(nome)}</h1>\n'
        + f'<p class="explica">{pn} del libro de {E(nome)}. Cada pregunta tiene 3 respuestas y una es correcta. '
        + "Si tiene dudas, toque la pista y lea el versículo.</p>\n"
        + SEM_JS
        + f'<a class="botao grande js-so" href="#quiz">Comenzar las preguntas de {E(nome)} &#8250;</a>\n'
        + INDICAR
        + '<section class="bloco" aria-labelledby="t-ler">\n'
        + f'<h2 id="t-ler">Lea {E(nome)} en su Biblia</h2>\n'
        + f"<p>Las respuestas están en el propio texto de la Biblia. Los versículos mostrados son de la {RV_INFO}. "
        + (f"Las preguntas son del capítulo {caps} de {E(nome)}.</p>\n" if um_cap
           else f"Las preguntas son de estos capítulos de {E(nome)}: {caps}.</p>\n")
        + f'<div class="botoes"><a class="botao contorno" href="{pre}index.html#livros">Elegir otro libro</a></div>\n'
        + "</section>\n"
        + "</section>\n"
        + TELA_QUIZ + "</main>\n" + BASE_FIXA
        + rodape(pre, ["dados/livros.js", f"dados/livro-{l['n']:02d}.js", "js/sorteio.js", "js/quiz.js"])
    )


def pagina_sobre(total):
    pre = ""
    return (
        cabeca("Acerca de | Preguntas Bíblicas", "Acerca de Preguntas Bíblicas: proyecto abierto, gratis y sin anuncios.",
               BASE + "acerca-de.html", pre, (PT + "sobre.html", EN + "about.html"))
        + "<body>\n" + topo(pre, PT + "sobre.html")
        + '<main id="conteudo" tabindex="-1">\n<section class="tela sobre-pagina" aria-labelledby="tituloSobre">\n'
        + '<h1 id="tituloSobre">Acerca del proyecto</h1>\n'
        + "<p><strong>Preguntas Bíblicas</strong><br>Sabiduría y Conocimiento</p>\n"
        + f'<p class="edicao-sobre">Texto bíblico: {RV_INFO}. Solo se actualizó la ortografía (por ejemplo, «fué» pasó a «fue»); las palabras y el sentido no cambiaron. ' + f'Proyecto: <a href="{RV_PROJ}">github.com/RomuloCSR/reina-valera-1909-ortografia-actualizada</a>.</p>\n'
        + "<ul>\n"
        + f"<li>{milhar(total)} preguntas de los 66 libros, con pista y el versículo.</li>\n"
        + "<li>Juegue aquí en el sitio, gratis.</li>\n"
        + "<li>Sin anuncios, sin registro y sin rastreo.</li>\n"
        + "<li>Para crecer en conocimiento y animar a leer la Biblia.</li>\n"
        + "</ul>\n"
        + "<p>Proyecto abierto y contribuciones:<br>github.com/RomuloCSR/preguntas-biblicas</p>\n"
        + f"<p>Donativos voluntarios al ministerio por PayPal: {PAYPAL}</p>\n"
        + '<h2 id="t-error">¿Encontró un error?</h2>\n'
        + "<p>Avísenos solo por GitHub, en la pestaña Issues. Escriba el libro, la pregunta y lo que está mal.</p>\n"
        + '<div class="botoes">\n' + INDICAR.replace("indicar js-indicar", "js-indicar").replace("botao contorno", "botao")
        + f'<a class="botao" href="{REPO}" target="_blank" rel="noopener noreferrer">Abrir GitHub</a>\n'
        + f'<a class="botao contorno" href="{ISSUES}" target="_blank" rel="noopener noreferrer">Informar un error (GitHub Issues)</a>\n'
        + '<a class="botao contorno" href="index.html">Volver al inicio</a>\n</div>\n'
        + baixar("t-baixar")
        + "</section>\n</main>\n"
        + rodape(pre, ["dados/livros.js", "js/quiz.js"])
    )


def pagina_politica():
    pre = ""
    return (
        cabeca("Política de privacidad | Preguntas Bíblicas",
               "Privacidad: sin anuncios, sin cookies de terceros, sin recoger datos.",
               BASE + "politica-de-privacidad.html", pre)
        + "<body>\n" + topo(pre, PT)
        + '<main id="conteudo" tabindex="-1">\n<section class="tela sobre-pagina" aria-labelledby="tituloPolitica">\n'
        + '<h1 id="tituloPolitica">Política de privacidad</h1>\n'
        + "<p>Última actualización: 10 de diciembre de 2026</p>\n"
        + '<h2>Resumen</h2>\n'
        + "<p>Este sitio (www.biblialivre.app.br/preguntas-biblicas/) no tiene registro, ni inicio de sesión, ni formularios, y no pide su correo. "
        + "No muestra anuncios y no carga nada de otras empresas: sin cookies de terceros, sin rastreo, sin analítica.</p>\n"
        + "<h2>Lo que queda en su dispositivo</h2>\n"
        + "<p>Su progreso en las preguntas, su mejor resultado por libro, su color y el modo claro u oscuro se guardan solo en su propio "
        + "navegador (localStorage). No contienen datos personales y no se nos envían. Para borrarlos, borre los datos de este sitio "
        + "en su navegador.</p>\n"
        + "<h2>Registros del servidor</h2>\n"
        + "<p>Como cualquier sitio web, el servidor de alojamiento puede guardar registros técnicos comunes de cada visita (como la dirección IP, "
        + "la fecha y la hora, y el tipo de navegador) para la seguridad y el funcionamiento. No los usamos para identificarle ni rastrearle, "
        + "y no los vendemos ni compartimos.</p>\n"
        + "<h2>Donativos</h2>\n"
        + f"<p>Los donativos son voluntarios y se hacen por PayPal ({PAYPAL}), en el propio sitio de PayPal y bajo la política de privacidad de PayPal. "
        + "Este sitio no maneja ningún dato de pago.</p>\n"
        + "<h2>Enlaces a otros sitios</h2>\n"
        + "<p>Los botones a GitHub y a la versión en portugués abren otras páginas, que tienen sus propias políticas.</p>\n"
        + "<h2>Sus derechos</h2>\n"
        + "<p>Según la Ley General de Protección de Datos de Brasil (LGPD, Ley 13.709/2018) y leyes semejantes, usted puede pedir la confirmación, "
        + "el acceso, la corrección o el borrado de datos personales. Como este sitio no recoge datos personales, normalmente no hay "
        + "nada que entregar, pero usted siempre puede escribirnos.</p>\n"
        + f"<p>Contacto: {PAYPAL}</p>\n"
        + '<div class="botoes"><a class="botao contorno" href="index.html">Volver al inicio</a></div>\n'
        + "</section>\n</main>\n"
        + rodape(pre, ["dados/livros.js", "js/quiz.js"])
    )


def pagina_404():
    """Aberta pelo servidor em qualquer pasta (.htaccess ErrorDocument): links com o caminho completo."""
    pre = RAIZ_WEB
    return (
        cabeca("Página no encontrada | Preguntas Bíblicas", "La página que usted buscó no existe en Preguntas Bíblicas.",
               BASE + "404.html", pre, indexar=False)
        + "<body>\n" + topo(pre, PT)
        + '<main id="conteudo" tabindex="-1">\n<section class="tela sobre-pagina" aria-labelledby="titulo404">\n'
        + '<h1 id="titulo404">Página no encontrada</h1>\n'
        + "<p>La página que usted buscó no existe o cambió de lugar.</p>\n"
        + f'<div class="botoes"><a class="botao" href="{pre}index.html">Ir al inicio</a>\n'
        + f'<a class="botao contorno" href="{pre}index.html#livros">Elegir un libro</a></div>\n'
        + "</section>\n</main>\n"
        + rodape(pre, ["dados/livros.js", "js/quiz.js"])
    )


def pagina_redir(destino, canonico, rotulo):
    """index.html mínimo de pasta: abrir a pasta leva à página certa (sem 403, sem lista). Fora do sitemap."""
    return (
        '<!DOCTYPE html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{E(rotulo)}</title>\n"
        '<meta name="robots" content="noindex">\n'
        f'<link rel="canonical" href="{canonico}">\n'
        f'<meta http-equiv="refresh" content="0; url={destino}">\n'
        "</head>\n<body>\n"
        f'<p><a href="{destino}">{E(rotulo)}</a></p>\n'
        "</body>\n</html>\n"
    )


def sitemap(urls):
    corpo = "".join(f"<url><loc>{u}</loc></url>\n" for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{corpo}</urlset>\n")


def gravar(rel, texto):
    caminho = os.path.join(SAIDA, rel)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "wb") as fh:
        fh.write(texto.encode("utf-8"))


def ler(caminho):
    return open(caminho, "rb").read().decode("utf-8-sig").replace("\r\n", "\n")


def js_dados(obj_js):
    return ("/* Generado por scripts/gerar_site.py (preguntas: dados/preguntas-es; versículos: Reina-Valera 1909 con ortografía actualizada, dominio público). "
            "No editar a mano. */\n" + obj_js)


def escrever_ajustes(ajustes):
    linhas = ["# Ajustes nas perguntas em espanhol", "",
              "Perguntas com nota do tradutor (diferença entre ARC-1911 e Reina-Valera 1909) e casos de numeração.",
              "Gerado por scripts/gerar_site.py a partir do campo \"note\"/\"ref\" de dados/preguntas-es.", "",
              f"Total: {len(ajustes)}", ""]
    linhas += [f"- {i}: {t}" for i, t in ajustes]
    os.makedirs(os.path.join(RAIZ, "_docs"), exist_ok=True)
    with open(os.path.join(RAIZ, "_docs", "ajustes.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(linhas) + "\n")


def main():
    rv = ler_rv()
    pt_slugs = ler_slugs(PT_LIVROS)
    en_slugs = ler_slugs(EN_LIVROS)
    livros, ajustes = ler_livros(rv)
    total = sum(l["q"] for l in livros)
    if os.path.isdir(SAIDA):
        shutil.rmtree(SAIDA)
    os.makedirs(SAIDA)

    # CSS sem os comentários (os do estilo base falam dos apps em português)
    css = ler(os.path.join(ASSETS, "css", "estilo-base.css")).rstrip("\n") + "\n\n" + ler(os.path.join(ASSETS, "css", "extra.css"))
    css = re.sub(r"\n{3,}", "\n\n", re.sub(r"/\*.*?\*/", "", css, flags=re.S))
    gravar("css/estilo.css", css)
    for f in ("sorteio.js", "tema.js", "relogio.js", "quiz.js"):
        gravar(f"js/{f}", ler(os.path.join(ASSETS, "js", f)))
    svg = re.sub(r"\s*<!--.*?-->", "", ler(os.path.join(ASSETS, "imagens", "icone.svg")), flags=re.S)
    gravar("imagens/icone.svg", svg)
    shutil.copyfile(os.path.join(ASSETS, "imagens", "icone.png"), os.path.join(SAIDA, "imagens", "icone.png"))

    meta = [{k: l[k] for k in ("n", "nome", "s", "t", "q")} for l in livros]
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    gravar("dados/livros.js", js_dados(
        f"window.QUIZ = window.QUIZ || {{p: {{}}}};\nQUIZ.total = {total};\nQUIZ.livros = {dump(meta)};\n"))
    gravar("dados/todas.js", js_dados("".join(f"QUIZ.p[{l['n']}] = {dump(l['perguntas'])};\n" for l in livros)))
    for l in livros:
        gravar(f"dados/livro-{l['n']:02d}.js", js_dados(f"QUIZ.p[{l['n']}] = {dump(l['perguntas'])};\n"))

    for sub in ("css", "js", "imagens", "dados"):
        gravar(f"{sub}/index.html", pagina_redir("../index.html", BASE, "Preguntas Bíblicas"))

    urls = [BASE, BASE + "acerca-de.html", BASE + "politica-de-privacidad.html"]
    gravar("index.html", pagina_inicio(livros, total))
    gravar("acerca-de.html", pagina_sobre(total))
    gravar("politica-de-privacidad.html", pagina_politica())
    gravar("404.html", pagina_404())
    gravar(".htaccess", f"ErrorDocument 404 {RAIZ_WEB}404.html\n")
    for l in livros:
        gravar(f"{l['s']}/{pag_livro(l)}", pagina_livro(l, pt_slugs[l["n"]], en_slugs[l["n"]]))
        gravar(f"{l['s']}/index.html", pagina_redir(pag_livro(l), f"{BASE}{l['s']}/{pag_livro(l)}", f"Preguntas de {l['nome']}"))
        urls.append(f"{BASE}{l['s']}/{pag_livro(l)}")
    gravar("sitemap.xml", sitemap(urls))
    escrever_ajustes(ajustes)
    print(f"livros={len(livros)} perguntas={total} paginas={len(urls)} ajustes={len(ajustes)} saida={SAIDA}")


if __name__ == "__main__":
    main()
