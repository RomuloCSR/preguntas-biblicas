#!/usr/bin/env python3
"""Confere o site gerado (site/preguntas-biblicas/). Saída: _docs/verificacao.txt

1. Perguntas: 1.338 = fonte pt-BR, mesmos ids e mesma distribuição nos 66 livros; dados/todas.js e
   dados/livro-NN.js = dados/preguntas-es (campo a campo), resposta certa decodificada = "correct",
   Pista = "Pista: lea {ref}".
2. Versículo de cada pergunta igual byte a byte ao arquivo Reina-Valera 1909 (ortografía actualizada) de fontes/rv1909-actualizada/, nunca vazio.
3. Palavras proibidas em todo o site (HTML, CSS, JS, perguntas, opções, pistas, aprendizados, texto de Compartir):
   niño/niña/niños/niñas/niñez/infancia, "Reina-Valera" sem 1909, 1960, NVI, PIX, vosotros; "criança".
   O versículo RV1909 fica como está (só é contado). Sem scripts de anúncio. Download de apps só nos 3 botões
   (início e Acerca de, em nenhuma outra página) e só as 3 páginas dos apps no texto de Compartir e no README.
4. Nenhuma resposta exposta: nenhuma pergunta e nenhuma resposta certa no HTML.
5. Links internos 0 quebrados; links externos só GitHub, Issues, projeto RV1909 actualizada, quiz-biblico e bible-quiz (conferidos nas listas de fontes/).
6. title <= 50 e description <= 70 únicos; lang="es"; canonical = sitemap; hreflang es, pt-BR, en.
7. Pastas com index.html; 404.html e .htaccess; sem dependência externa; sem BOM.
"""
import glob
import html
import json
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

from livros_es import LIVROS
from rv1909 import RAIZ, VPL, ler_rv, texto_site

JSONS = os.path.join(RAIZ, "fontes", "pt-br", "livros")
ES = os.path.join(RAIZ, "dados", "preguntas-es")
PASTA = "preguntas-biblicas"
SITE = os.path.join(RAIZ, "site", PASTA)
PT_PAGINAS = os.path.join(RAIZ, "fontes", "pt-br", "paginas-quiz-biblico.txt")  # páginas do site em português
EN_PAGINAS = os.path.join(RAIZ, "fontes", "en", "paginas-bible-quiz.txt")      # páginas do site em inglês
BASE = "https://www.biblialivre.app.br/preguntas-biblicas/"
RAIZ_WEB = "/preguntas-biblicas/"
PT = "https://www.biblialivre.app.br/quiz-biblico/"
EN = "https://www.biblialivre.app.br/bible-quiz/"
GITHUB = "https://github.com/RomuloCSR"
REPO = "https://github.com/RomuloCSR/preguntas-biblicas"
ISSUES = "https://github.com/RomuloCSR/preguntas-biblicas/issues"
RV_PROJ = "https://github.com/RomuloCSR/reina-valera-1909-ortografia-actualizada"  # Acerca de (versão 1.1)
PAYPAL_LINHA = "Donativos voluntarios al ministerio por PayPal: rocosari@gmail.com"
EDICAO = "Texto bíblico: Reina-Valera 1909 (ortografía actualizada) · Dominio público"
PROIBIDO = re.compile(r"(?<!\w)(niñ[oa]s?|niñez|infancia|vosotr[oa]s|NVI|PIX|crian[çc]a)(?!\w)|1960|21980934118"
                      r"|Reina[\s\-]*Valera(?![\s\-]*1909)", re.I)
ANUNCIO = re.compile(r"adsbygoogle|googlesyndication|ca-pub-|doubleclick|googletagmanager|<ins\b", re.I)
APPS = re.compile(r"\.apk\b|\bAPK\b|/releases/|\.tar\.gz|-windows-app|-linux-app|android-app|celular-android"
                  r"|descargu?e la app|descargar la app", re.I)
# Só estes links de apps são permitidos (dono, 10/12/2026): os 3 botões de download (início e Acerca de)
# e as 3 páginas dos repositórios no texto de Compartir e no README. Qualquer outro link de app continua proibido.
BAIXAR = [
    "https://github.com/RomuloCSR/preguntas-biblicas-celular-android-apk/releases/latest/download/PreguntasBiblicas.apk",
    "https://github.com/RomuloCSR/preguntas-biblicas-windows-app/releases/latest/download/PreguntasBiblicas-Windows.zip",
    "https://github.com/RomuloCSR/preguntas-biblicas-linux-app/releases/latest/download/PreguntasBiblicas-Linux.tar.gz",
]
REPOS_APPS = [
    "https://github.com/RomuloCSR/preguntas-biblicas-celular-android-apk",
    "https://github.com/RomuloCSR/preguntas-biblicas-windows-app",
    "https://github.com/RomuloCSR/preguntas-biblicas-linux-app",
]
APPS_PERMITIDO = ["Android: descargue el archivo .apk y tóquelo para instalar.", "archivo .apk", "archivo .tar.gz",
                  "Descargue la app:"]
PAGINAS_BOTOES = ("index.html", "acerca-de.html")


def sem_apps_permitidos(t):
    for s in BAIXAR + REPOS_APPS + APPS_PERMITIDO:  # os mais longos primeiro (download antes do repo)
        t = t.replace(s, "")
    return t


class Leitor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.ids, self.scripts, self.css, self.alt = [], set(), [], [], {}
        self.titulo = self.desc = self.canon = self.refresh = self.lang = None
        self.noindex = False
        self.texto, self.attrs = [], []
        self._t = False

    def handle_starttag(self, tag, at):
        a = dict(at)
        self.attrs += [v for k, v in at if v and k in ("content", "alt", "title", "aria-label")]
        if tag == "html":
            self.lang = a.get("lang")
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "link" and a.get("rel") == "canonical":
            self.canon = a.get("href")
        elif tag == "link" and a.get("rel") == "alternate":
            self.alt[a.get("hreflang")] = a.get("href")
        else:
            for k in ("href", "src"):
                if k in a:
                    self.links.append(a[k])
        if tag == "script" and "src" in a:
            self.scripts.append(a["src"])
        if tag == "link" and a.get("rel") == "stylesheet":
            self.css.append(a.get("href"))
        if tag == "meta" and a.get("name") == "robots" and "noindex" in a.get("content", ""):
            self.noindex = True
        if tag == "meta" and (a.get("http-equiv") or "").lower() == "refresh":
            self.refresh = a.get("content", "").split("url=", 1)[-1]
            self.links.append(self.refresh)
        if tag == "meta" and a.get("name") == "description":
            self.desc = a.get("content")
        if tag == "title":
            self._t = True; self.titulo = ""

    def handle_endtag(self, tag):
        if tag == "title":
            self._t = False

    def handle_data(self, d):
        if self._t:
            self.titulo += d
        self.texto.append(d)


def ler_dados_js(caminho):
    out = {}
    for ln in open(caminho, encoding="utf-8").read().splitlines():
        m = re.match(r"^QUIZ\.p\[(\d+)\] = (\[.*\]);$", ln)
        if m:
            out[int(m.group(1))] = json.loads(m.group(2))
    return out


def indice_certo(q):
    return (q["c"] - sum(ord(c) for c in q["id"]) % 3 + 3) % 3


def existe_em(url, base, lista):
    """https://www.biblialivre.app.br/<site>/x/y.html está na lista de páginas daquele site?"""
    resto = url[len(base):] or "index.html"
    return resto in set(open(lista, encoding="utf-8").read().split())


def pt_existe(url):
    return url.startswith(PT) and existe_em(url, PT, PT_PAGINAS)


def en_existe(url):
    return url.startswith(EN) and existe_em(url, EN, EN_PAGINAS)


def main():
    rel, falhas = [], []

    def dizer(s=""):
        print(s); rel.append(s)

    def falhou(s):
        falhas.append(s); dizer("  FALHA: " + s)

    rv = ler_rv()
    linhas_vpl = set(open(VPL, "rb").read().decode("utf-8").splitlines())

    # ---------- fonte ----------
    fonte, es = {}, {}
    for arq in sorted(glob.glob(os.path.join(JSONS, "[0-9][0-9]-*.json"))):
        n = int(os.path.basename(arq)[:2])
        fonte[n] = json.load(open(arq, encoding="utf-8"))
        es[n] = json.load(open(os.path.join(ES, os.path.basename(arq)), encoding="utf-8"))
    n_fonte = sum(len(v) for v in fonte.values())
    dizer(f"Fonte pt-BR: {n_fonte} perguntas em {len(fonte)} livros ({JSONS})")
    dizer(f"Tradução: {sum(len(v) for v in es.values())} perguntas em {len(es)} arquivos ({ES})")
    dizer(f"Texto Reina-Valera 1909: {VPL} ({len(rv)} versículos com texto)")

    # ---------- 1. perguntas ----------
    dizer("")
    dizer("1. Perguntas no site x fonte x tradução")
    meta_txt = open(os.path.join(SITE, "dados", "livros.js"), encoding="utf-8").read()
    total_meta = int(re.search(r"QUIZ\.total = (\d+);", meta_txt).group(1))
    meta = json.loads(re.search(r"QUIZ\.livros = (\[.*\]);", meta_txt).group(1))
    todas = ler_dados_js(os.path.join(SITE, "dados", "todas.js"))
    por_livro = {}
    for n in range(1, 67):
        por_livro.update(ler_dados_js(os.path.join(SITE, "dados", f"livro-{n:02d}.js")))
    if todas != por_livro:
        falhou("todas.js diferente de livro-NN.js")
    dif, falt, distrib, sem_ref = 0, 0, 0, []
    for n, lista in fonte.items():
        site = todas.get(n, [])
        if [q["id"] for q in site] != [q["id"] for q in lista] or [q["id"] for q in es[n]] != [q["id"] for q in lista]:
            falt += 1
        if len(site) != len(lista):
            distrib += 1
        for qe, qs in zip(es[n], site):
            if (qs["p"] != qe["question"] or qs["o"] != qe["options"] or qs["a"] != qe["lesson"]
                    or "ABC"[indice_certo(qs)] != qe["correct"] or qs["d"] != "Pista: lea " + qs["v"]
                    or set(qs) != {"id", "p", "o", "c", "d", "v", "t", "a"}):
                dif += 1
            if qe.get("ref") and qs["v"] != qe["ref"]:
                sem_ref.append(qe["id"])
    n_site = sum(len(v) for v in todas.values())
    dizer(f"  site: {n_site} perguntas em {len(todas)} livros | livros com ids/ordem diferentes: {falt} | "
          f"livros com contagem diferente: {distrib} | perguntas diferentes da tradução: {dif}")
    dizer(f"  perguntas com 'ref' próprio: {sum(1 for v in es.values() for q in v if q.get('ref'))}, "
          f"usando outro versículo: {len(sem_ref)} {sem_ref}")
    if n_site != n_fonte or len(todas) != 66 or falt or distrib or dif or sem_ref:
        falhou("perguntas não batem com a fonte/tradução")
    ok_meta = total_meta == n_fonte and len(meta) == 66 and all(
        m["q"] == len(fonte[m["n"]]) and m["nome"] == LIVROS[m["n"] - 1][3] for m in meta)
    dizer(f"  dados/livros.js: total {total_meta}, 66 livros com nome e contagem certos: {ok_meta}")
    if not ok_meta:
        falhou("dados/livros.js")

    # ---------- 2. versículos ----------
    dizer("")
    dizer("2. Versículos x arquivo Reina-Valera 1909 baixado (byte a byte)")
    ruins, faixas, mudou_ref = [], 0, []
    for n, lista in todas.items():
        _, cod, vpl, nome, refnome = LIVROS[n - 1]
        for q, qf in zip(lista, fonte[n]):
            m = re.match(r"^" + re.escape(refnome) + r" (\d+):(\d+)(?:-(\d+))?$", q["v"])
            if not m:
                ruins.append(f"{q['id']} ref {q['v']}"); continue
            cap, ini, fim = int(m.group(1)), int(m.group(2)), int(m.group(3) or m.group(2))
            esperado = texto_site(rv, vpl, q["v"][len(refnome) + 1:])
            if not esperado or not q["t"].strip() or q["t"].encode("utf-8") != esperado.encode("utf-8"):
                ruins.append(f"{q['id']} texto diferente ou vazio")
            for v in range(ini, fim + 1):  # cada versículo é uma linha inteira do arquivo baixado
                if f"{vpl} {cap}:{v} {rv.get((vpl, cap, v))}" not in linhas_vpl:
                    ruins.append(f"{q['id']} {cap}:{v} não é linha do VPL")
            if fim > ini:
                faixas += 1
            pt_cv = qf["versiculo"].rsplit(" ", 1)[1].replace("–", "-")
            if pt_cv != q["v"][len(refnome) + 1:]:
                mudou_ref.append(f"{qf['versiculo']} -> {q['v']}")
    dizer(f"  {n_site} versículos conferidos ({faixas} com mais de um versículo) | diferentes ou vazios: {len(ruins)}")
    dizer(f"  Referências com número diferente da ARC: {len(mudou_ref)} {mudou_ref}")
    for r in ruins[:20]:
        falhou(r)

    # ---------- páginas ----------
    arquivos = [os.path.join(d, f) for d, _, fs in os.walk(SITE) for f in fs]
    htmls = [p for p in arquivos if p.endswith(".html")]
    lidos = {p: Leitor() for p in htmls}
    for p, r in lidos.items():
        r.feed(open(p, encoding="utf-8").read())
    p404 = os.path.join(SITE, "404.html")
    redir = {p: r for p, r in lidos.items() if r.noindex and p != p404}
    paginas = {p: r for p, r in lidos.items() if p not in redir and p != p404}
    relp = lambda p: os.path.relpath(p, SITE).replace(os.sep, "/")
    textos = {p: open(p, encoding="utf-8").read() for p in arquivos if not p.endswith(".png")}

    # ---------- 3. palavras ----------
    dizer("")
    dizer("3. Palavras e conteúdos proibidos")
    # dados/*.js: tudo menos o versículo ("t"), que fica como está na RV1909
    sem_versos = {}
    for p, t in textos.items():
        if relp(p).startswith("dados/") and p.endswith(".js") and "QUIZ.p[" in t:
            t = "\n".join(json.dumps([{k: v for k, v in q.items() if k != "t"} for q in lista], ensure_ascii=False)
                          for lista in ler_dados_js(p).values())
        sem_versos[p] = t
    achou = sorted({f"{relp(p)}: {m.group(0)}" for p, t in sem_versos.items() for m in PROIBIDO.finditer(t)})
    dizer(f"  niño/niña/niñez/infancia, Reina-Valera sem 1909, 1960, NVI, PIX, vosotros, criança (site todo, menos o versículo): {len(achou)} {achou[:20]}")
    if achou:
        falhou("palavra proibida")
    nos_versos = sum(1 for lista in todas.values() for q in lista if PROIBIDO.search(q["t"]))
    dizer(f"  (versículos RV1909 com 'niño', 'vosotros' etc., mostrados como estão, sem mudar nada: {nos_versos})")
    readme = open(os.path.join(RAIZ, "README.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(RAIZ, "README.md")) else ""
    r_ruim = [m.group(0) for m in PROIBIDO.finditer(readme)] + [m.group(0) for m in APPS.finditer(sem_apps_permitidos(readme))]
    r_sem_repos = [u for u in REPOS_APPS if u + ")" not in readme]
    dizer(f"  README.md: existe {bool(readme)} | proibidos/apps fora das 3 páginas: {r_ruim} | páginas dos apps faltando: {r_sem_repos}")
    if not readme or r_ruim or r_sem_repos:
        falhou("README.md")
    achou = [relp(p) for p, t in textos.items() if ANUNCIO.search(t)]
    dizer(f"  anúncio: {len(achou)} {achou}")
    if achou:
        falhou("anúncio")
    achou = [relp(p) for p, t in textos.items() if APPS.search(sem_apps_permitidos(t))]
    dizer(f"  download de apps fora dos 3 botões e das 3 páginas dos apps: {len(achou)} {achou}")
    if achou:
        falhou("download de apps")
    sem_botoes = [n for n in PAGINAS_BOTOES
                  if [textos[os.path.join(SITE, n)].count(f'href="{u}"') for u in BAIXAR] != [1, 1, 1]
                  or "Descargue Preguntas Bíblicas gratis" not in textos[os.path.join(SITE, n)]]
    com_botoes = sorted(relp(p) for p, t in textos.items()
                        if (any(u in t for u in BAIXAR) or "baixar-apps" in t and p.endswith(".html"))
                        and relp(p) not in PAGINAS_BOTOES)
    dizer(f"  Seção de download (3 botões) no início e no Acerca de: faltam em {sem_botoes} | em outras páginas: {com_botoes}")
    if sem_botoes or com_botoes:
        falhou("botões de download")
    qjs = textos[os.path.join(SITE, "js", "quiz.js")]
    sem_repos = [u for u in REPOS_APPS if u + "\\n" not in qjs]
    dizer(f"  Compartir (js/quiz.js): páginas dos 3 apps presentes, faltando: {sem_repos}")
    if sem_repos:
        falhou("Compartir sem as páginas dos apps")
    sem_paypal = [relp(p) for p, r in list(paginas.items()) + [(p404, lidos[p404])] if PAYPAL_LINHA not in " ".join(r.texto)]
    sem_edicao = [relp(p) for p, r in list(paginas.items()) + [(p404, lidos[p404])]
                  if EDICAO not in re.sub(r"\s+", " ", html.unescape(" ".join(r.texto)))]
    dizer(f"  Páginas sem a linha do PayPal: {len(sem_paypal)} | sem '{EDICAO}': {len(sem_edicao)} {sem_edicao}")
    if sem_paypal or sem_edicao:
        falhou("PayPal / edição no topo")
    pista = [relp(p) for p, t in textos.items() if p.endswith(".html") and 'id="btnDica"' in t and "Pista" not in t]
    com_quiz = [relp(p) for p, t in textos.items() if p.endswith(".html") and 'id="btnDica"' in t]
    dizer(f"  Páginas com o botão 💡 Pista: {len(com_quiz)} (sem o texto 'Pista': {len(pista)})")
    if pista or len(com_quiz) != 67:
        falhou("botão Pista")

    # ---------- 4. respostas ----------
    dizer("")
    dizer("4. Nenhuma resposta exposta no HTML")
    nomes_livros = {l[3] for l in LIVROS}
    # o lema fixo do topo ("Sabiduría y Conocimiento") não é resposta exposta
    vis = {p: (html.unescape(" ".join(r.texto)) + " " + textos[p]).replace("Sabiduría y Conocimiento", "")
           for p, r in lidos.items()}
    expostas, perguntas_html, nomes = [], [], []
    for lista in todas.values():
        for q in lista:
            certa = q["o"][indice_certo(q)]
            if certa in nomes_livros or any(re.search(r"\b" + re.escape(certa) + r"\b", n) for n in nomes_livros):
                nomes.append(f"{q['id']} '{certa}'"); continue
            for p, t in vis.items():
                if len(certa) >= 4 and re.search(r"(?<![\w])" + re.escape(certa) + r"(?![\w])", t):
                    expostas.append(f"{q['id']} '{certa}' em {relp(p)}")
                if q["p"] in t:
                    perguntas_html.append(f"{q['id']} em {relp(p)}")
    dizer(f"  respostas certas encontradas no HTML: {len(expostas)} | perguntas no HTML: {len(perguntas_html)}")
    for e in expostas[:30]:
        dizer("    " + e)
    dizer(f"  respostas que são nome de livro (só aparecem na lista de livros): {len(nomes)} {', '.join(nomes)}")
    if perguntas_html:
        falhou("pergunta no HTML")

    # ---------- 5. links ----------
    dizer("")
    dizer("5. Links")
    quebrados, externos, n_links = [], set(), 0
    for p, r in lidos.items():
        for l in r.links:
            u = urlsplit(l)
            if u.scheme or l.startswith("//"):
                externos.add(l); continue
            n_links += 1
            if u.path.startswith(RAIZ_WEB):  # página 404: caminho completo
                alvo = os.path.normpath(os.path.join(SITE, unquote(u.path[len(RAIZ_WEB):])))
            elif u.path.startswith("/"):
                quebrados.append(f"{relp(p)} -> {l} (fora da pasta)"); continue
            else:
                alvo = os.path.normpath(os.path.join(os.path.dirname(p), unquote(u.path))) if u.path else p
            if u.path.endswith("/") or os.path.isdir(alvo):
                alvo = os.path.join(alvo, "index.html")
            if not os.path.abspath(alvo).startswith(os.path.abspath(SITE) + os.sep):
                quebrados.append(f"{relp(p)} -> {l} (fora da pasta)")
            elif not os.path.isfile(alvo):
                quebrados.append(f"{relp(p)} -> {l}")
            elif u.fragment and alvo.endswith(".html") and not u.fragment.startswith(("quiz", "livros", "inicio")):
                if u.fragment not in lidos[os.path.normpath(alvo)].ids:
                    quebrados.append(f"{relp(p)} -> {l} (âncora)")
    dizer(f"  {n_links} links internos conferidos, quebrados: {len(quebrados)}")
    for q in quebrados[:20]:
        falhou(q)
    ext_ruins = []
    for l in sorted(externos):
        if l in (GITHUB, REPO, ISSUES, RV_PROJ) or l in BAIXAR or pt_existe(l) or en_existe(l):
            continue
        if l.startswith(BASE):  # og:image, og:url da 404
            resto = l[len(BASE):]
            if os.path.isfile(os.path.join(SITE, *resto.split("/"))) or not resto:
                continue
        ext_ruins.append(l)
    pt_links = sorted(l for l in externos if l.startswith(PT))
    en_links = sorted(l for l in externos if l.startswith(EN))
    dizer(f"  Links externos: {len(externos)} diferentes (GitHub, Issues, {len(pt_links)} páginas do quiz-biblico e "
          f"{len(en_links)} do bible-quiz conferidas nas listas de fontes/) | ruins: {len(ext_ruins)} {ext_ruins}")
    if ext_ruins:
        falhou("link externo inesperado")

    # ---------- 6. títulos, canonical, sitemap, hreflang ----------
    dizer("")
    dizer("6. Títulos, descrições, idioma, canonical, sitemap e hreflang")
    titulos, descs, prob = {}, {}, []
    for p, r in list(paginas.items()) + [(p404, lidos[p404])]:
        rp = relp(p)
        if r.lang != "es":
            prob.append(f"lang {rp}: {r.lang}")
        titulos.setdefault(r.titulo, []).append(rp)
        descs.setdefault(r.desc, []).append(rp)
        if not r.titulo or len(r.titulo) > 50:
            prob.append(f"title > 50: {rp}")
        if not r.desc or len(r.desc) > 70:
            prob.append(f"description > 70: {rp}")
        if p == p404:
            if not r.noindex or r.canon or r.alt:
                prob.append("404.html: precisa de noindex, sem canonical e sem hreflang")
            continue
        esperado = BASE if rp == "index.html" else BASE + rp
        if r.canon != esperado:
            prob.append(f"canonical {rp}: {r.canon}")
        if rp != "politica-de-privacidad.html":
            a = r.alt
            if set(a) != {"es", "pt-BR", "en"} or a.get("es") != esperado or not pt_existe(a["pt-BR"]) or not en_existe(a["en"]):
                prob.append(f"hreflang {rp}: {a}")
    for p, r in redir.items():
        alvo = os.path.normpath(os.path.join(os.path.dirname(p), r.refresh or ""))
        canon = BASE if alvo == os.path.join(SITE, "index.html") else BASE + relp(alvo)
        if not (relp(p).endswith("index.html") and os.path.isfile(alvo) and r.canon == canon and r.lang == "es"):
            prob.append(f"index de pasta ruim: {relp(p)}")
    rep_t = [k for k, v in titulos.items() if len(v) > 1]
    rep_d = [k for k, v in descs.items() if len(v) > 1]
    dizer(f"  {len(paginas)} páginas + 404 | maior title {max(len(t) for t in titulos)} | maior description {max(len(d) for d in descs)} | "
          f"títulos repetidos {len(rep_t)} | descrições repetidas {len(rep_d)} | problemas {len(prob)}")
    for q in prob[:20] + rep_t + rep_d:
        falhou(str(q))
    sm = open(os.path.join(SITE, "sitemap.xml"), encoding="utf-8").read()
    locs = re.findall(r"<loc>([^<]+)</loc>", sm)
    canon = sorted(r.canon for r in paginas.values())
    dizer(f"  sitemap.xml: {len(locs)} URLs, iguais aos canonical das {len(canon)} páginas: {sorted(locs) == canon}")
    if sorted(locs) != canon:
        falhou("sitemap x canonical")
    com_alt = sum(1 for r in paginas.values() if r.alt)
    dizer(f"  hreflang (es, pt-BR, en) em {com_alt} páginas; páginas pt-BR e en conferidas nas listas de fontes/")
    dizer(f"  robots.txt: {os.path.isfile(os.path.join(SITE, 'robots.txt'))} (o bible-quiz não tem)")

    # ---------- 7. pastas, dependências, BOM ----------
    dizer("")
    dizer("7. Pastas, 404, dependências e codificação")
    sem_index = [os.path.relpath(d, SITE) for d, _, fs in os.walk(SITE) if "index.html" not in fs]
    dizer(f"  Pastas: {sum(1 for _ in os.walk(SITE))}, sem index.html: {len(sem_index)} {sem_index} | index de pasta (noindex): {len(redir)}")
    if sem_index:
        falhou("pasta sem index.html")
    ht = open(os.path.join(SITE, ".htaccess"), encoding="utf-8").read() if os.path.isfile(os.path.join(SITE, ".htaccess")) else ""
    dizer(f"  .htaccess: {ht.strip()!r}")
    if ht != f"ErrorDocument 404 {RAIZ_WEB}404.html\n":
        falhou(".htaccess")
    soltos = [f for f in os.listdir(os.path.dirname(SITE)) if f != os.path.basename(SITE)]
    if soltos:
        falhou(f"arquivos soltos fora de {PASTA}/: {soltos}")
    ext = [f"{relp(p)}: {s}" for p, r in lidos.items() for s in r.scripts + r.css if urlsplit(s).scheme or s.startswith("//")]
    dizer(f"  Scripts/CSS de fora: {len(ext)} {ext}")
    if ext:
        falhou("dependência externa")
    bom = [relp(p) for p in arquivos if open(p, "rb").read(3) == b"\xef\xbb\xbf"]
    dizer(f"  Arquivos com BOM: {len(bom)}")
    if bom:
        falhou(f"BOM: {bom}")

    dizer("")
    total = sum(os.path.getsize(p) for p in arquivos)
    maior = sorted(((os.path.getsize(p), relp(p)) for p in arquivos), reverse=True)[:3]
    dizer(f"Arquivos: {len(arquivos)} ({len(htmls)} HTML: {len(paginas)} páginas + 404 + {len(redir)} index de pasta) | total {total/1024/1024:.2f} MB")
    dizer("Maiores: " + "; ".join(f"{n} {s/1024:.1f} KB" for s, n in maior))
    ok = not falhas and not expostas
    dizer("RESULTADO: " + ("PASSOU" if ok else f"FALHOU ({len(falhas) + (1 if expostas else 0)} problemas)"))
    os.makedirs(os.path.join(RAIZ, "_docs"), exist_ok=True)
    with open(os.path.join(RAIZ, "_docs", "verificacao.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(rel) + "\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
