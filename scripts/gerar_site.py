#!/usr/bin/env python3
"""Gera o site estático Bible Quiz (versão em inglês do quiz-biblico) em site/bible-quiz/.

Fontes:
  fontes/pt-br/livros/NN-XXX.json                    as 1.338 perguntas pt-BR (id e versículo: ordem e referência)
  dados/perguntas-en/NN-XXX.json                     tradução: question, options, correct, lesson (+ ref, note)
  fontes/web/engwebp_vpl.txt                         texto bíblico WEB baixado (versículos copiados como estão)
  fontes/pt-br/livros.js                             pastas do site em português (hreflang)
  (fontes/LEIA-ME.md diz de onde veio cada arquivo de fontes/)
  assets/                                            css, js e ícones
A resposta certa nunca vai para o HTML; no arquivo de dados ela vai codificada (campo "c").

Uso (WSL):  python3 scripts/gerar_site.py
"""
import glob
import html
import json
import os
import re
import shutil
import sys

from livros_en import LIVROS, slug
from web import POR_CODIGO, RAIZ, ler_web, texto_site

JSONS = os.path.join(RAIZ, "fontes", "pt-br", "livros")
PT_LIVROS = os.path.join(RAIZ, "fontes", "pt-br", "livros.js")
EN = os.path.join(RAIZ, "dados", "perguntas-en")
ASSETS = os.path.join(RAIZ, "assets")
SAIDA = os.path.join(RAIZ, "site", "bible-quiz")

BASE = "https://www.biblialivre.app.br/bible-quiz/"
PT = "https://www.biblialivre.app.br/quiz-biblico/"
GITHUB = "https://github.com/RomuloCSR"
PAYPAL = "rocosari@gmail.com"
WEB_INFO = "WEB, a public domain Bible in modern English"
# Botões de download dos apps, mesma forma do quiz-biblico (dono, 07/12/2026)
BAIXAR = [
    ("Android", ".apk file", "https://github.com/RomuloCSR/bible-quiz-android-app-apk/releases/latest/download/BibleQuiz.apk"),
    ("Windows", ".zip file", "https://github.com/RomuloCSR/bible-quiz-windows-app/releases/latest/download/BibleQuiz-Windows.zip"),
    ("Linux", ".tar.gz file", "https://github.com/RomuloCSR/bible-quiz-linux-app/releases/latest/download/BibleQuiz-Linux.tar.gz"),
]
RE_REF = re.compile(r"^(.+) (\d+:[\d\-]+)$")
E = html.escape
V = "20261203"


def milhar(n):
    return f"{n:,}"


def plural(n, um, varios):
    return f"{milhar(n)} {um if n == 1 else varios}"


def codigo_certo(qid, indice):
    """Mesma conta do quiz.js (indiceCerto), ao contrário."""
    return (indice + sum(ord(c) for c in qid) % 3) % 3


def ler_pt_slugs():
    txt = open(PT_LIVROS, encoding="utf-8").read()
    meta = json.loads(re.search(r"QUIZ\.livros = (\[.*\]);", txt).group(1))
    return {m["n"]: m["s"] for m in meta}


def ler_livros(web):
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
        en = json.load(open(os.path.join(EN, base), encoding="utf-8"))
        if [q["id"] for q in en] != [q["id"] for q in fonte]:
            sys.exit(f"{base}: ids da tradução diferentes da fonte")
        lista, caps = [], set()
        for qf, q in zip(fonte, en):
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
            texto = texto_site(web, vpl, cv)
            if texto is None:
                sys.exit(f"ref sem texto WEB: {q['id']} {ref}")
            caps.add(int(cv.split(":")[0]))
            if q.get("ref") and cv != pt_cv:
                ajustes.append((q["id"], f"numeração: ARC {qf['versiculo']} = WEB {ref}"))
            if q.get("note"):
                ajustes.append((q["id"], q["note"]))
            lista.append({
                "id": q["id"], "p": q["question"], "o": q["options"],
                "c": codigo_certo(q["id"], "ABC".index(q["correct"])),
                "d": f"Hint: read {ref}", "v": ref, "t": texto, "a": q["lesson"],
            })
        livros.append({"n": n, "nome": nome, "s": slug(nome), "t": "AT" if n <= 39 else "NT",
                       "q": len(lista), "perguntas": lista, "caps": sorted(caps)})
    return livros, ajustes


def pag_livro(l):
    return f"{l['s']}-quiz.html"


# ---------------------------------------------------------------- partes comuns

def cabeca(titulo, desc, url, pre, alternos=None, tipo="website"):
    """alternos: endereço da página equivalente no quiz-biblico (pt-BR), para o hreflang."""
    if len(titulo) > 50 or len(desc) > 70:
        sys.exit(f"título/descrição longos: {titulo!r} {desc!r}")
    alt = ""
    if alternos:
        alt = (f'<link rel="alternate" hreflang="en-US" href="{url}">\n'
               f'<link rel="alternate" hreflang="pt-BR" href="{alternos}">\n'
               f'<link rel="alternate" hreflang="x-default" href="{url}">\n')
    return (
        '<!DOCTYPE html>\n<html lang="en-US" data-cor="padrao" data-modo="claro">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        f"<title>{E(titulo)}</title>\n"
        f'<meta name="description" content="{E(desc)}">\n'
        f'<link rel="canonical" href="{url}">\n'
        + alt +
        f'<meta property="og:type" content="{tipo}">\n'
        '<meta property="og:locale" content="en_US">\n'
        '<meta property="og:site_name" content="Bible Quiz">\n'
        f'<meta property="og:title" content="{E(titulo)}">\n'
        f'<meta property="og:description" content="{E(desc)}">\n'
        f'<meta property="og:url" content="{url}">\n'
        f'<meta property="og:image" content="{BASE}imagens/icone.png">\n'
        '<meta name="theme-color" content="#2C3E50">\n'
        f'<link rel="icon" href="{pre}imagens/icone.svg" type="image/svg+xml">\n'
        f'<link rel="icon" href="{pre}imagens/icone.png" type="image/png">\n'
        f'<link rel="stylesheet" href="{pre}css/estilo.css?v={V}">\n'
        f'<script src="{pre}js/tema.js"></script>\n'
        f'<script src="{pre}js/relogio.js" defer></script>\n'
        "</head>\n"
    )


CASA = ('<svg class="simbolo" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2.6 1.9 11.1a1.1 1.1 0 0 0 1.4 1.7l.9-.8V20a1.4 1.4 0 0 0 1.4 1.4h4.3v-6.2h4.2v6.2h4.3a1.4 1.4 0 0 0 1.4-1.4v-8l.9.8a1.1 1.1 0 0 0 1.4-1.7Z"/></svg>')


def topo(pre, pt_url):
    """Barra de data e hora, banner roxo (leva à mesma página em português) e o cabeçalho do quiz."""
    return (
        '<a class="pular" href="#conteudo">Skip to content</a>\n'
        '<div id="data-hora" class="data-hora" aria-live="off"></div>\n'
        f'<a class="banner-arc" href="{pt_url}" hreflang="pt-BR" lang="pt-BR">Em português: '
        "<strong>Quiz Bíblico</strong>, as mesmas perguntas dos 66 livros. Jogar &rarr;</a>\n"
        '<header class="topo">\n'
        f'<a class="botao icone" id="btnInicio" href="{pre}index.html" aria-label="Home" title="Home">{CASA}</a>\n'
        '<div class="info">\n<p class="marca">Bible Quiz</p>\n'
        '<p class="edicao"><span class="junto">Bible text: WEB</span> · <span class="junto">Public domain</span></p>\n'
        '<p class="onde" id="onde">Wisdom and Knowledge</p>\n</div>\n'
        '<button type="button" class="icone js-so" id="btnCor" title="Color: Default, Blue, Wine or Green" '
        'aria-label="Change the color"><span class="amostra" aria-hidden="true"></span></button>\n'
        '<button type="button" class="icone js-so" id="btnTema" aria-label="Dark mode" title="Light or dark mode"></button>\n'
        f'<a class="botao icone sobre" id="btnSobre" href="{pre}about.html" aria-label="About" title="About">?</a>\n'
        "</header>\n"
    )


def rodape(pre, scripts):
    js = "".join(f'<script src="{pre}{s}"></script>\n' for s in scripts)
    return (
        '<div id="aviso-copiado" class="aviso-flutuante" role="status" aria-live="polite" hidden></div>\n'
        '<footer class="rodape-site">\n'
        f'<p><a class="botao" href="{GITHUB}" target="_blank" rel="noopener noreferrer">'
        'See all projects on GitHub (open source, so you can check) <span aria-hidden="true">↗</span></a></p>\n'
        '<p class="rodape-aberto">Open project: github.com/RomuloCSR</p>\n'
        f'<p class="rodape-aberto">Voluntary donations to the ministry via PayPal: {PAYPAL}</p>\n'
        f'<p><a class="botao contorno" href="{pre}privacy-policy.html">Privacy Policy</a></p>\n'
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
        f'<h2 id="{idt}">Download Bible Quiz for free</h2>\n'
        "<p>The apps have the same questions, work without internet and have no ads.</p>\n"
        f'<ul class="baixar-apps">\n{botoes}</ul>\n'
        '<p class="nota-pequena">Android: download the .apk file and tap it to install.</p>\n'
        "</section>\n"
    )


SEM_JS = ('<noscript><p class="aviso sem-js">To play, turn on JavaScript in your browser. '
          "The list of books is below.</p></noscript>\n")

TELA_QUIZ = """<section id="telaQuiz" class="tela" hidden aria-labelledby="pergunta">
<div class="indicador">
<span id="indicador" class="chip">General · 1 of 1</span>
<span id="placar" class="chip placar">Correct: 0 of 0</span>
</div>
<p id="aviso" class="aviso" hidden></p>
<p id="livroDaPergunta" class="livro-da-pergunta" hidden></p>
<h1 id="pergunta" class="pergunta" tabindex="-1">Question</h1>
<div class="opcoes" id="opcoes" role="group" aria-label="Answers"></div>
<button type="button" class="botao contorno dica" id="btnDica" aria-expanded="false" aria-controls="caixaDica">&#128161; <span id="textoDica">Hint</span></button>
<div id="caixaDica" class="caixa versiculo" hidden>
<p class="ref" id="dicaRef"></p>
<p class="verso" id="dicaTexto"></p>
<p class="nota">The hint is not the answer and costs no points.</p>
</div>
<div id="resultado" class="resultado" hidden>
<p id="veredito" class="veredito" role="status" tabindex="-1"></p>
<div class="caixa versiculo">
<p class="ref" id="respRef"></p>
<p class="verso" id="respTexto"></p>
</div>
<div class="caixa aprendizado">
<p class="ref">Lesson</p>
<p id="respAprendizado"></p>
</div>
</div>
</section>
<section id="telaFim" class="tela fim" hidden aria-labelledby="fimTitulo">
<h1 id="fimTitulo" class="titulo-grande" tabindex="-1">Result</h1>
<p class="fim-modo" id="fimModo"></p>
<p class="fim-numero"><span id="fimAcertos">0</span><span class="fim-de"> of <span id="fimTotal">0</span></span></p>
<p class="fim-frase" id="fimFrase"></p>
<p class="fim-msg" id="fimMsg"></p>
<div class="desafio">
<p id="fimDesafio">Next challenge</p>
<button type="button" class="botao grande" id="btnDesafio">Accept the challenge &#8250;</button>
</div>
<div class="fim-acoes">
<button type="button" class="botao grande contorno" id="btnDeNovo">Play again &#8635;</button>
<a class="botao grande contorno" id="btnOutro" href="#inicio">Back to home</a>
</div>
</section>
"""

BASE_FIXA = """<div class="base-fixa">
<div class="barra-proxima" id="barraProxima" hidden>
<button type="button" class="botao grande" id="btnProxima">Next question &#8250;</button>
</div>
</div>
"""

INDICAR = '<button type="button" class="botao contorno indicar js-indicar js-so">&#128228; Share</button>\n'


# ---------------------------------------------------------------- páginas

def pagina_inicio(livros, total):
    pre = ""
    n_at = sum(l["q"] for l in livros if l["t"] == "AT")
    n_nt = total - n_at

    def lista(t):
        return "".join(
            f'<a class="livro" href="{l["s"]}/{pag_livro(l)}#quiz"><span class="livro-nome">{E(l["nome"])}</span>'
            f'<span class="livro-qtd">{plural(l["q"], "question", "questions")}</span>'
            f'<span class="livro-feito" data-num="{l["n"]}" hidden></span></a>\n'
            for l in livros if l["t"] == t
        )
    desc = f"Free Bible Quiz: {milhar(total)} questions from all 66 books, with hints and verses."
    if len(desc) > 70:
        desc = f"Bible Quiz: {milhar(total)} questions from the 66 books, with hint and verse."
    return (
        cabeca("Bible Quiz | Wisdom and Knowledge", desc, BASE, pre, PT)
        + "<body>\n" + topo(pre, PT)
        + '<main id="conteudo" tabindex="-1">\n'
        + '<section id="telaInicio" class="tela" aria-labelledby="tituloInicio">\n'
        + '<h1 id="tituloInicio" class="titulo-grande">Bible Quiz</h1>\n'
        + '<p class="explica">Answer random questions. Each has three choices, and one is correct. If you are unsure, tap the hint and read the verse.</p>\n'
        + SEM_JS
        + '<div class="modos">\n'
        + f'<a class="modo" href="#quiz/geral"><span class="modo-nome">General</span><span class="modo-sub">Whole Bible · {plural(total, "question", "questions")}</span></a>\n'
        + f'<a class="modo" href="#quiz/at"><span class="modo-nome">Old Testament</span><span class="modo-sub">Genesis to Malachi · {plural(n_at, "question", "questions")}</span></a>\n'
        + f'<a class="modo" href="#quiz/nt"><span class="modo-nome">New Testament</span><span class="modo-sub">Matthew to Revelation · {plural(n_nt, "question", "questions")}</span></a>\n'
        + '<a class="modo contorno" href="#livros"><span class="modo-nome">By book</span><span class="modo-sub">Choose one of the 66 books</span></a>\n'
        + "</div>\n" + INDICAR
        + '<section class="bloco" aria-labelledby="t-passatempo">\n'
        + '<h2 id="t-passatempo">Bible Quiz: Wisdom and Knowledge</h2>\n'
        + f"<p>The {milhar(total)} questions from the Bible’s 66 books help you grow in knowledge and encourage Bible reading. "
        + f"The verses come from the {WEB_INFO}.</p>\n"
        + "<p>Each question has 3 answers and one is right. After you answer, you see the verse and a lesson. "
        + "Your progress is saved only on this device.</p>\n"
        + "<p>Free, with no ads and no sign-up.</p>\n"
        + "</section>\n"
        + baixar("t-baixar")
        + "</section>\n"
        + '<section id="telaLivros" class="tela" aria-labelledby="tituloLivros">\n'
        + '<h2 id="tituloLivros" class="titulo-grande">By book</h2>\n'
        + '<p class="explica">Tap a book to start.</p>\n'
        + f'<h2 class="secao">Old Testament <span class="secao-qtd">39 books</span></h2>\n<div class="livros">\n{lista("AT")}</div>\n'
        + f'<h2 class="secao">New Testament <span class="secao-qtd">27 books</span></h2>\n<div class="livros">\n{lista("NT")}</div>\n'
        + "</section>\n"
        + TELA_QUIZ + "</main>\n" + BASE_FIXA
        + rodape(pre, ["dados/livros.js", "dados/todas.js", "js/sorteio.js", "js/quiz.js"])
    )


def pagina_livro(l, pt_slug):
    pre = "../"
    nome, n = l["nome"], l["q"]
    url = f"{BASE}{l['s']}/{pag_livro(l)}"
    pt_url = f"{PT}{pt_slug}/quiz-de-{pt_slug}.html"
    titulo = f"{nome} Quiz | Bible Quiz with Hints"
    if len(titulo) > 50:
        titulo = f"{nome} Quiz | Bible Quiz"
    pn = plural(n, "question", "questions")
    desc = f"{nome} Bible quiz: {pn} with a hint and the verse to read."
    if len(desc) > 70:
        desc = f"{nome} Bible quiz: {pn} with a hint and the verse."
    if len(desc) > 70:
        desc = f"{nome} quiz: {pn} with a hint and the verse."
    caps = ", ".join(str(c) for c in l["caps"])
    um_cap = len(l["caps"]) == 1
    return (
        cabeca(titulo, desc, url, pre, pt_url)
        + f'<body data-livro="{l["n"]}">\n' + topo(pre, pt_url)
        + '<main id="conteudo" tabindex="-1">\n'
        + '<section id="telaInicio" class="tela" aria-labelledby="tituloInicio">\n'
        + f'<h1 id="tituloInicio" class="titulo-grande">{E(nome)} Quiz</h1>\n'
        + f'<p class="explica">{pn} from the book of {E(nome)}. Each question has 3 answers and one is right. '
        + "If in doubt, tap the hint and read the verse.</p>\n"
        + SEM_JS
        + f'<a class="botao grande js-so" href="#quiz">Start the {E(nome)} quiz &#8250;</a>\n'
        + INDICAR
        + '<section class="bloco" aria-labelledby="t-ler">\n'
        + f'<h2 id="t-ler">Read {E(nome)} in your Bible</h2>\n'
        + f"<p>The answers are in the Bible text itself. The verses shown come from the {WEB_INFO}. "
        + (f"The questions come from {E(nome)} chapter {caps}.</p>\n" if um_cap
           else f"The questions come from these chapters of {E(nome)}: {caps}.</p>\n")
        + f'<div class="botoes"><a class="botao contorno" href="{pre}index.html#livros">Choose another book</a></div>\n'
        + "</section>\n"
        + "</section>\n"
        + TELA_QUIZ + "</main>\n" + BASE_FIXA
        + rodape(pre, ["dados/livros.js", f"dados/livro-{l['n']:02d}.js", "js/sorteio.js", "js/quiz.js"])
    )


def pagina_sobre(total):
    pre = ""
    return (
        cabeca("About | Bible Quiz", "About the Bible Quiz: an open project, free, with no ads.", BASE + "about.html", pre, PT + "sobre.html")
        + "<body>\n" + topo(pre, PT + "sobre.html")
        + '<main id="conteudo" tabindex="-1">\n<section class="tela sobre-pagina" aria-labelledby="tituloSobre">\n'
        + '<h1 id="tituloSobre">About the Project</h1>\n'
        + "<p><strong>Bible Quiz</strong><br>Wisdom and Knowledge</p>\n"
        + f'<p class="edicao-sobre">Bible text: {WEB_INFO}. The verses are shown exactly as they are in that text.</p>\n'
        + "<ul>\n"
        + f"<li>{milhar(total)} questions from the 66 books, with a hint and the verse.</li>\n"
        + "<li>Play here on the site, for free.</li>\n"
        + "<li>No ads, no sign-up and no tracking.</li>\n"
        + "<li>To grow in knowledge and to encourage reading the Bible.</li>\n"
        + "</ul>\n"
        + "<p>Open project and contributions:<br>github.com/RomuloCSR</p>\n"
        + f"<p>Voluntary donations to the ministry via PayPal: {PAYPAL}</p>\n"
        + '<div class="botoes">\n' + INDICAR.replace("indicar js-indicar", "js-indicar").replace("botao contorno", "botao")
        + f'<a class="botao" href="{GITHUB}" target="_blank" rel="noopener noreferrer">Open GitHub</a>\n'
        + '<a class="botao contorno" href="index.html">Back to home</a>\n</div>\n'
        + baixar("t-baixar")
        + "</section>\n</main>\n"
        + rodape(pre, ["dados/livros.js", "js/quiz.js"])
    )


def pagina_politica():
    pre = ""
    return (
        cabeca("Privacy Policy | Bible Quiz", "Bible Quiz privacy: no ads, no third-party cookies, no data collected.",
               BASE + "privacy-policy.html", pre)
        + "<body>\n" + topo(pre, PT)
        + '<main id="conteudo" tabindex="-1">\n<section class="tela sobre-pagina" aria-labelledby="tituloPolitica">\n'
        + '<h1 id="tituloPolitica">Privacy Policy</h1>\n'
        + "<p>Last updated: December 3, 2026</p>\n"
        + '<h2>Summary</h2>\n'
        + "<p>This site (www.biblialivre.app.br/bible-quiz/) has no sign-up, no login and no forms, and it does not ask for your email. "
        + "It shows no ads and loads nothing from other companies: no third-party cookies, no tracking, no analytics.</p>\n"
        + "<h2>What stays on your device</h2>\n"
        + "<p>Your quiz progress, your best score per book, your color and the light or dark mode are saved only in your own "
        + "browser (localStorage). They contain no personal data and are not sent to us. To erase them, clear this site's data "
        + "in your browser.</p>\n"
        + "<h2>Server logs</h2>\n"
        + "<p>Like any website, the hosting server may keep standard technical records of each visit (such as IP address, "
        + "date and time, and browser type) for security and operation. We do not use them to identify or track you, "
        + "and we do not sell or share them.</p>\n"
        + "<h2>Donations</h2>\n"
        + f"<p>Donations are voluntary and made through PayPal ({PAYPAL}), on PayPal's own site and under PayPal's own privacy policy. "
        + "This site does not handle any payment data.</p>\n"
        + "<h2>Links to other sites</h2>\n"
        + "<p>Buttons to GitHub and to the Portuguese version open other pages, which have their own policies.</p>\n"
        + "<h2>Your rights</h2>\n"
        + "<p>Under Brazil's General Data Protection Law (LGPD, Law 13,709/2018) and similar laws, you may ask for confirmation, "
        + "access, correction or deletion of personal data. Since we do not collect personal data on this site, there is usually "
        + "nothing to deliver, but you can always write to us.</p>\n"
        + f"<p>Contact: {PAYPAL}</p>\n"
        + '<div class="botoes"><a class="botao contorno" href="index.html">Back to home</a></div>\n'
        + "</section>\n</main>\n"
        + rodape(pre, ["dados/livros.js", "js/quiz.js"])
    )


def pagina_redir(destino, canonico, rotulo):
    """index.html mínimo de pasta: abrir a pasta leva à página certa (sem 403, sem lista). Fora do sitemap."""
    return (
        '<!DOCTYPE html>\n<html lang="en-US">\n<head>\n<meta charset="utf-8">\n'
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
    return ("/* Generated by scripts/gerar_site.py (questions: dados/perguntas-en; verses: WEB, public domain). "
            "Do not edit by hand. */\n" + obj_js)


def escrever_ajustes(ajustes):
    linhas = ["# Ajustes nas perguntas em inglês", "",
              "Perguntas que mudaram para caber no versículo WEB (mesmo fato bíblico) e casos de numeração.",
              "Gerado por scripts/gerar_site.py a partir do campo \"note\"/\"ref\" de dados/perguntas-en.", "",
              f"Total: {len(ajustes)}", ""]
    linhas += [f"- {i}: {t}" for i, t in ajustes]
    os.makedirs(os.path.join(RAIZ, "_docs"), exist_ok=True)
    with open(os.path.join(RAIZ, "_docs", "ajustes.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(linhas) + "\n")


def main():
    web = ler_web()
    pt_slugs = ler_pt_slugs()
    livros, ajustes = ler_livros(web)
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
        gravar(f"{sub}/index.html", pagina_redir("../index.html", BASE, "Bible Quiz"))

    urls = [BASE, BASE + "about.html", BASE + "privacy-policy.html"]
    gravar("index.html", pagina_inicio(livros, total))
    gravar("about.html", pagina_sobre(total))
    gravar("privacy-policy.html", pagina_politica())
    for l in livros:
        gravar(f"{l['s']}/{pag_livro(l)}", pagina_livro(l, pt_slugs[l["n"]]))
        gravar(f"{l['s']}/index.html", pagina_redir(pag_livro(l), f"{BASE}{l['s']}/{pag_livro(l)}", f"{l['nome']} Quiz"))
        urls.append(f"{BASE}{l['s']}/{pag_livro(l)}")
    gravar("sitemap.xml", sitemap(urls))
    escrever_ajustes(ajustes)
    print(f"livros={len(livros)} perguntas={total} paginas={len(urls)} ajustes={len(ajustes)} saida={SAIDA}")


if __name__ == "__main__":
    main()
