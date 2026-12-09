"""Lê o texto bíblico Reina-Valera 1909 (ortografía actualizada) e monta o versículo de uma referência.

Arquivo: fontes/rv1909-actualizada/rv1909-ortografia-actualizada_vpl.txt (versão 1.1, 09/12/2026; só a grafia
mudou em relação ao original fontes/rv1909/spaRV1909_vpl.txt, que fica só como referência).
O texto é copiado como está no arquivo: para um intervalo (ex. 13:8-9) os
versículos são unidos com um espaço. No arquivo há 18 versículos vazios (ex. JON 1:17): ali a RV1909 numera
diferente e o texto está no versículo vizinho. Versículo vazio conta como "não existe".
"""
import os
import re

from livros_es import LIVROS

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
VPL = os.path.join(RAIZ, "fontes", "rv1909-actualizada", "rv1909-ortografia-actualizada_vpl.txt")
RE_LINHA = re.compile(r"^(\S+) (\d+):(\d+) ?(.*)$")
RE_REF = re.compile(r"^(\d+):(\d+)(?:-(\d+))?$")


def ler_rv():
    """{(código VPL, cap, vers): texto}. Versículos vazios ficam de fora."""
    rv = {}
    with open(VPL, encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.rstrip("\r\n")
            if not ln:
                continue
            m = RE_LINHA.match(ln)
            if not m:
                raise SystemExit("linha VPL inesperada: " + ln[:60])
            if m.group(4).strip():
                rv[(m.group(1), int(m.group(2)), int(m.group(3)))] = m.group(4)
    return rv


def vazios():
    """[(código VPL, cap, vers)] dos versículos vazios do arquivo (ali a RV1909 numera diferente)."""
    out = []
    with open(VPL, encoding="utf-8") as fh:
        for ln in fh:
            m = RE_LINHA.match(ln.rstrip("\r\n"))
            if m and not m.group(4).strip():
                out.append((m.group(1), int(m.group(2)), int(m.group(3))))
    return out


def _faixa(capvers):
    m = RE_REF.match(capvers)
    if not m:
        return None
    cap, ini = int(m.group(1)), int(m.group(2))
    return cap, ini, int(m.group(3) or ini)


def versiculo(rv, vpl, capvers):
    """capvers = '13:8' ou '13:8-9'. Devolve o texto RV1909 ou None se faltar algum versículo."""
    f = _faixa(capvers)
    if not f:
        return None
    cap, ini, fim = f
    partes = []
    for v in range(ini, fim + 1):
        t = rv.get((vpl, cap, v))
        if not t:  # falta ou linha vazia no VPL: a Pista nunca pode ficar vazia (dono, 09/12)
            return None
        partes.append(t)
    return " ".join(partes)


def texto_site(rv, vpl, capvers):
    """Texto mostrado no site. Um versículo: o texto como está.
    Intervalo (13:8-9): "8 <texto do 8> 9 <texto do 9>", igual ao formato do quiz-biblico."""
    f = _faixa(capvers)
    if not f:
        return None
    cap, ini, fim = f
    if fim == ini:
        return rv.get((vpl, cap, ini))
    partes = []
    for v in range(ini, fim + 1):
        t = rv.get((vpl, cap, v))
        if t is None:
            return None
        partes.append(f"{v} {t}")
    return " ".join(partes)


POR_CODIGO = {c: (n, c, vpl, nome, ref) for n, c, vpl, nome, ref in LIVROS}
