#!/usr/bin/env python3
"""Confere o site gerado (site/bible-quiz/). Saída: _docs/verificacao.txt

1. Perguntas: 1.338 = fonte pt-BR, mesmos ids e mesma distribuição nos 66 livros; dados/todas.js e
   dados/livro-NN.js = dados/perguntas-en (campo a campo), resposta certa decodificada = "correct".
2. Versículo de cada pergunta igual byte a byte ao arquivo WEB baixado (engwebp_vpl.txt).
3. Palavras proibidas: nome completo da tradução (em qualquer arquivo); "child"/"kid" nos textos do site
   (HTML, perguntas, opções, dicas, lições, texto de compartilhar; o versículo WEB fica como está);
   "criança"; PIX; scripts de anúncio; download de apps fora dos 3 botões (só início e About)
   e das 3 páginas dos apps no texto do Share.
4. Nenhuma resposta exposta: nenhuma pergunta e nenhuma resposta certa no HTML.
5. Links internos 0 quebrados; links externos só GitHub e quiz-biblico (conferidos na lista fontes/pt-br/paginas-quiz-biblico.txt).
6. title <= 50 e description <= 70 únicos; lang="en-US"; canonical = sitemap; hreflang.
7. Pastas com index.html; sem dependência externa; sem BOM.
"""
import glob
import html
import json
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

from livros_en import LIVROS
from web import RAIZ, POR_CODIGO, VPL, ler_web, texto_site

JSONS = os.path.join(RAIZ, "fontes", "pt-br", "livros")
EN = os.path.join(RAIZ, "dados", "perguntas-en")
SITE = os.path.join(RAIZ, "site", "bible-quiz")
PT_PAGINAS = os.path.join(RAIZ, "fontes", "pt-br", "paginas-quiz-biblico.txt")  # páginas do site em português
BASE = "https://www.biblialivre.app.br/bible-quiz/"
PT = "https://www.biblialivre.app.br/quiz-biblico/"
GITHUB = "https://github.com/RomuloCSR"
NOME_PROIBIDO = re.compile(r"world\s*english", re.I)
CRIANCA = re.compile(r"(?<![\w.\-])(child|kid)", re.I)
ANUNCIO = re.compile(r"adsbygoogle|googlesyndication|ca-pub-|doubleclick|googletagmanager|<ins\b", re.I)
PIX = re.compile(r"\bPIX\b|21980934118", re.I)
APPS = re.compile(r"\.apk\b|/releases/|App Windows|App Linux|Android APK|biblia-almeida-1911-windows-app", re.I)
# Só estes links de apps são permitidos (dono, 07/12/2026): os 3 botões de download (início e About)
# e as 3 páginas dos repositórios no texto do Share. Qualquer outro link de app continua proibido.
BAIXAR = [
    "https://github.com/RomuloCSR/bible-quiz-android-app-apk/releases/latest/download/BibleQuiz.apk",
    "https://github.com/RomuloCSR/bible-quiz-windows-app/releases/latest/download/BibleQuiz-Windows.zip",
    "https://github.com/RomuloCSR/bible-quiz-linux-app/releases/latest/download/BibleQuiz-Linux.tar.gz",
]
REPOS_APPS = [
    "https://github.com/RomuloCSR/bible-quiz-android-app-apk",
    "https://github.com/RomuloCSR/bible-quiz-windows-app",
    "https://github.com/RomuloCSR/bible-quiz-linux-app",
]
APPS_PERMITIDO = ["Android: download the .apk file and tap it to install.", ".apk file"]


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


def pt_existe(url):
    """https://www.biblialivre.app.br/quiz-biblico/x/y.html está na lista de páginas do site em português?"""
    resto = url[len(PT):] or "index.html"
    return resto in set(open(PT_PAGINAS, encoding="utf-8").read().split())


def main():
    rel, falhas = [], []

    def dizer(s=""):
        print(s); rel.append(s)

    def falhou(s):
        falhas.append(s); dizer("  FALHA: " + s)

    web = ler_web()
    linhas_vpl = set(open(VPL, "rb").read().decode("utf-8").splitlines())

    # ---------- fonte ----------
    fonte, en = {}, {}
    for arq in sorted(glob.glob(os.path.join(JSONS, "[0-9][0-9]-*.json"))):
        n = int(os.path.basename(arq)[:2])
        fonte[n] = json.load(open(arq, encoding="utf-8"))
        en[n] = json.load(open(os.path.join(EN, os.path.basename(arq)), encoding="utf-8"))
    n_fonte = sum(len(v) for v in fonte.values())
    dizer(f"Fonte pt-BR: {n_fonte} perguntas em {len(fonte)} livros ({JSONS})")
    dizer(f"Tradução: {sum(len(v) for v in en.values())} perguntas em {len(en)} arquivos ({EN})")
    dizer(f"Texto WEB: {VPL} ({len(web)} versículos)")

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
    dif, falt, distrib = 0, 0, 0
    for n, lista in fonte.items():
        site = todas.get(n, [])
        if [q["id"] for q in site] != [q["id"] for q in lista] or [q["id"] for q in en[n]] != [q["id"] for q in lista]:
            falt += 1
        if len(site) != len(lista):
            distrib += 1
        for qe, qs in zip(en[n], site):
            if (qs["p"] != qe["question"] or qs["o"] != qe["options"] or qs["a"] != qe["lesson"]
                    or "ABC"[indice_certo(qs)] != qe["correct"] or qs["d"] != "Hint: read " + qs["v"]
                    or set(qs) != {"id", "p", "o", "c", "d", "v", "t", "a"}):
                dif += 1
    n_site = sum(len(v) for v in todas.values())
    dizer(f"  site: {n_site} perguntas em {len(todas)} livros | livros com ids/ordem diferentes: {falt} | "
          f"livros com contagem diferente: {distrib} | perguntas diferentes da tradução: {dif}")
    if n_site != n_fonte or len(todas) != 66 or falt or distrib or dif:
        falhou("perguntas não batem com a fonte/tradução")
    ok_meta = total_meta == n_fonte and len(meta) == 66 and all(
        m["q"] == len(fonte[m["n"]]) and m["nome"] == LIVROS[m["n"] - 1][3] for m in meta)
    dizer(f"  dados/livros.js: total {total_meta}, 66 livros com nome e contagem certos: {ok_meta}")
    if not ok_meta:
        falhou("dados/livros.js")

    # ---------- 2. versículos ----------
    dizer("")
    dizer("2. Versículos x arquivo WEB baixado (byte a byte)")
    ruins, faixas, mudou_ref = [], 0, []
    for n, lista in todas.items():
        _, cod, vpl, nome, refnome = LIVROS[n - 1]
        for q, qf in zip(lista, fonte[n]):
            m = re.match(r"^" + re.escape(refnome) + r" (\d+):(\d+)(?:-(\d+))?$", q["v"])
            if not m:
                ruins.append(f"{q['id']} ref {q['v']}"); continue
            cap, ini, fim = int(m.group(1)), int(m.group(2)), int(m.group(3) or m.group(2))
            esperado = texto_site(web, vpl, q["v"][len(refnome) + 1:])
            if esperado is None or q["t"].encode("utf-8") != esperado.encode("utf-8"):
                ruins.append(f"{q['id']} texto diferente")
            for v in range(ini, fim + 1):  # cada versículo é uma linha inteira do arquivo baixado
                if f"{vpl} {cap}:{v} {web.get((vpl, cap, v))}" not in linhas_vpl:
                    ruins.append(f"{q['id']} {cap}:{v} não é linha do VPL")
            if fim > ini:
                faixas += 1
            pt_cv = qf["versiculo"].rsplit(" ", 1)[1].replace("–", "-")
            if pt_cv != q["v"][len(refnome) + 1:]:
                mudou_ref.append(f"{qf['versiculo']} -> {q['v']}")
    dizer(f"  {n_site} versículos conferidos ({faixas} com mais de um versículo) | diferentes: {len(ruins)}")
    dizer(f"  Referências com número diferente da ARC: {len(mudou_ref)} {mudou_ref}")
    for r in ruins[:20]:
        falhou(r)

    # ---------- páginas ----------
    arquivos = [os.path.join(d, f) for d, _, fs in os.walk(SITE) for f in fs]
    htmls = [p for p in arquivos if p.endswith(".html")]
    lidos = {p: Leitor() for p in htmls}
    for p, r in lidos.items():
        r.feed(open(p, encoding="utf-8").read())
    redir = {p: r for p, r in lidos.items() if r.noindex}
    paginas = {p: r for p, r in lidos.items() if p not in redir}
    relp = lambda p: os.path.relpath(p, SITE).replace(os.sep, "/")
    textos = {p: open(p, encoding="utf-8").read() for p in arquivos if not p.endswith(".png")}

    # ---------- 3. palavras ----------
    dizer("")
    dizer("3. Palavras e conteúdos proibidos")
    nome = [relp(p) for p, t in textos.items() if NOME_PROIBIDO.search(t)]
    dizer(f"  Nome completo da tradução (qualquer arquivo): {len(nome)} {nome}")
    if nome:
        falhou("nome completo da tradução")
    cri = []
    for p, r in lidos.items():
        t = " ".join(r.texto + r.attrs)
        if CRIANCA.search(t) or re.search("crian[çc]a", t, re.I):
            cri.append(relp(p))
    for p in glob.glob(os.path.join(SITE, "js", "*.js")) + glob.glob(os.path.join(SITE, "css", "*.css")):
        if CRIANCA.search(textos[p]) or re.search("crian[çc]a", textos[p], re.I):
            cri.append(relp(p))
    nos_dados = [q["id"] for lista in todas.values() for q in lista
                 if CRIANCA.search(" ".join([q["p"], *q["o"], q["a"], q["d"]]))]
    nos_versos = sum(1 for lista in todas.values() for q in lista if CRIANCA.search(q["t"]))
    dizer(f"  'child'/'kid'/'criança' no HTML, CSS, JS: {len(cri)} {cri} | em perguntas, opções, dicas e lições: {len(nos_dados)} {nos_dados}")
    dizer(f"  (versículos WEB que têm a palavra 'children' etc., mostrados como estão: {nos_versos})")
    if cri or nos_dados:
        falhou("palavra child/kid")
    for rot, rx in (("PIX", PIX), ("anúncio", ANUNCIO)):
        achou = [relp(p) for p, t in textos.items() if rx.search(t)]
        dizer(f"  {rot}: {len(achou)} {achou}")
        if achou:
            falhou(rot)
    achou = [relp(p) for p, t in textos.items() if APPS.search(sem_apps_permitidos(t))]
    dizer(f"  download de apps fora dos 3 botões e das 3 páginas dos apps: {len(achou)} {achou}")
    if achou:
        falhou("download de apps")
    sem_botoes = [n for n in ("index.html", "about.html")
                  if [textos[os.path.join(SITE, n)].count(f'href="{u}"') for u in BAIXAR] != [1, 1, 1]]
    com_botoes = sorted(relp(p) for p, t in textos.items()
                        if any(u in t for u in BAIXAR) and relp(p) not in ("index.html", "about.html"))
    dizer(f"  Botões de download (3) no início e no About: faltam em {sem_botoes} | em outras páginas: {com_botoes}")
    if sem_botoes or com_botoes:
        falhou("botões de download")
    sem_paypal = [relp(p) for p, r in paginas.items() if "Voluntary donations to the ministry via PayPal: rocosari@gmail.com" not in " ".join(r.texto)]
    dizer(f"  Páginas sem a linha do PayPal: {len(sem_paypal)}")
    if sem_paypal:
        falhou("PayPal")

    # ---------- 4. respostas ----------
    dizer("")
    dizer("4. Nenhuma resposta exposta no HTML")
    nomes_livros = {l[3] for l in LIVROS}
    # o lema fixo do topo ("Wisdom and Knowledge", igual ao "Sabedoria e Conhecimento") não é resposta exposta
    vis = {p: (html.unescape(" ".join(r.texto)) + " " + textos[p]).replace("Wisdom and Knowledge", "")
           for p, r in lidos.items()}
    expostas, perguntas_html, nomes = [], [], []
    for lista in todas.values():
        for q in lista:
            certa = q["o"][indice_certo(q)]
            if certa in nomes_livros or any(re.search(r"\b" + re.escape(certa) + r"\b", n) for n in nomes_livros):
                # a resposta é (parte do) nome de um livro: "Mark", "Solomon" (Song of Solomon)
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
        if l == GITHUB or l in BAIXAR:
            continue
        if l.startswith(PT) and pt_existe(l):
            continue
        if l.startswith(BASE):  # og:image
            if os.path.isfile(os.path.join(SITE, *l[len(BASE):].split("/"))):
                continue
        ext_ruins.append(l)
    pt_links = sorted(l for l in externos if l.startswith(PT))
    dizer(f"  Links externos: {len(externos)} diferentes (GitHub, {len(pt_links)} páginas do quiz-biblico conferidas em fontes/pt-br/paginas-quiz-biblico.txt) | ruins: {len(ext_ruins)} {ext_ruins}")
    if ext_ruins:
        falhou("link externo inesperado")

    # ---------- 6. títulos, canonical, sitemap, hreflang ----------
    dizer("")
    dizer("6. Títulos, descrições, idioma, canonical, sitemap e hreflang")
    titulos, descs, prob = {}, {}, []
    for p, r in paginas.items():
        rp = relp(p)
        esperado = BASE if rp == "index.html" else BASE + rp
        if r.canon != esperado:
            prob.append(f"canonical {rp}: {r.canon}")
        if r.lang != "en-US":
            prob.append(f"lang {rp}: {r.lang}")
        titulos.setdefault(r.titulo, []).append(rp)
        descs.setdefault(r.desc, []).append(rp)
        if not r.titulo or len(r.titulo) > 50:
            prob.append(f"title > 50: {rp}")
        if not r.desc or len(r.desc) > 70:
            prob.append(f"description > 70: {rp}")
        if rp != "privacy-policy.html":
            a = r.alt
            if a.get("en-US") != esperado or a.get("x-default") != esperado or not a.get("pt-BR", "").startswith(PT) \
                    or not pt_existe(a["pt-BR"]):
                prob.append(f"hreflang {rp}: {a}")
    for p, r in redir.items():
        alvo = os.path.normpath(os.path.join(os.path.dirname(p), r.refresh or ""))
        canon = BASE if alvo == os.path.join(SITE, "index.html") else BASE + relp(alvo)
        if not (relp(p).endswith("index.html") and os.path.isfile(alvo) and r.canon == canon and r.lang == "en-US"):
            prob.append(f"index de pasta ruim: {relp(p)}")
    rep_t = [k for k, v in titulos.items() if len(v) > 1]
    rep_d = [k for k, v in descs.items() if len(v) > 1]
    dizer(f"  {len(paginas)} páginas | maior title {max(len(t) for t in titulos)} | maior description {max(len(d) for d in descs)} | "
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
    dizer(f"  hreflang (en-US, pt-BR, x-default) em {com_alt} páginas; páginas pt-BR conferidas em fontes/pt-br/paginas-quiz-biblico.txt")

    # ---------- 7. pastas, dependências, BOM ----------
    dizer("")
    dizer("7. Pastas, dependências e codificação")
    sem_index = [os.path.relpath(d, SITE) for d, _, fs in os.walk(SITE) if "index.html" not in fs]
    dizer(f"  Pastas: {sum(1 for _ in os.walk(SITE))}, sem index.html: {len(sem_index)} {sem_index} | index de pasta (noindex): {len(redir)}")
    if sem_index:
        falhou("pasta sem index.html")
    soltos = [f for f in os.listdir(os.path.dirname(SITE)) if f != os.path.basename(SITE)]
    if soltos:
        falhou(f"arquivos soltos fora de bible-quiz/: {soltos}")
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
    dizer(f"Arquivos: {len(arquivos)} ({len(htmls)} HTML: {len(paginas)} páginas + {len(redir)} index de pasta) | total {total/1024/1024:.2f} MB")
    dizer("Maiores: " + "; ".join(f"{n} {s/1024:.1f} KB" for s, n in maior))
    ok = not falhas and not expostas
    dizer("RESULTADO: " + ("PASSOU" if ok else f"FALHOU ({len(falhas) + (1 if expostas else 0)} problemas)"))
    os.makedirs(os.path.join(RAIZ, "_docs"), exist_ok=True)
    with open(os.path.join(RAIZ, "_docs", "verificacao.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(rel) + "\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
