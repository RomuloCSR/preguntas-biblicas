#!/usr/bin/env python3
"""Confere os arquivos dados/preguntas-es/NN-XXX.json contra _docs/trabalho/NN-XXX.json.

Uso: python3 -B scripts/checar_traducao.py [NN-XXX ...]   (sem argumento: todos)
Erros param o site. Avisos pedem revisão (ex.: resposta certa sem palavra em comum com o versículo RV1909).
"""
import glob
import json
import os
import re
import sys

from livros_es import sem_acento
from rv1909 import RAIZ, POR_CODIGO, ler_rv, versiculo

TRAB = os.path.join(RAIZ, "_docs", "trabalho")
ES = os.path.join(RAIZ, "dados", "preguntas-es")
CAMPOS = {"id", "question", "options", "correct", "lesson", "ref", "note"}

# Regra do dono: nunca apresentar como feito para crianças. Sem PIX. Sem outras Bíblias.
PROIBIDO = re.compile(r"\bni[ñn](o|a|os|as|ez)\b|\binfancia\b|\bPIX\b|\bNVI\b|\b1960\b|"
                      r"Reina[- ]Valera(?!\s+1909)", re.I)
# Espanhol neutro: "ustedes", não "vosotros".
VOSOTROS = re.compile(r"\bvosotr[oa]s\b", re.I)
VUESTRO = re.compile(r"\bvuestr[oa]s?\b|\b\w+(?:áis|éis)\b", re.I)
# Letras do português que não existem no espanhol (sinal de texto não traduzido).
PORTUGUES = re.compile(r"[ãõçâêôàÃÕÇÂÊÔÀ]")
# Só letras latinas do espanhol, números, pontuação comum e ¿ ¡ « » “ ” ‘ ’ — –.
FORA = re.compile(r"[^A-Za-z0-9áéíóúüñÁÉÍÓÚÜÑ¿¡\s.,;:!?()'\"«»\u2018\u2019\u201c\u201d\u2013\u2014\-/]")
PALAVRA = re.compile(r"[A-Za-záéíóúüñÁÉÍÓÚÜÑ]+")
VAZIAS = set(sem_acento(w) for w in """el la los las un una unos unas de del al a en y e o u que se su sus lo le les
con por para como pero mas más sin sobre entre hasta desde cuando donde quien quién cual cuál qué
este esta estos estas ese esa esos esas aquel aquella esto eso ser es son fue fué era eran está estaba
han ha había hay muy también tambien todo toda todos todas otro otra otros otras nos mi mis tu tus
él ella ellos ellas yo tú usted ustedes dijo dice decir porque pues así aun aún ya no ni sí si
según cada vez dios""".split())


def palavras(t):
    return {sem_acento(w.lower()) for w in PALAVRA.findall(t) if len(w) >= 3} - VAZIAS


def raiz(w):
    for suf in ("aciones", "amiento", "imiento", "ación", "acion", "mente", "ando", "iendo", "aron", "ieron",
                "ados", "idas", "idos", "adas", "ado", "ido", "ada", "ida", "aba", "ará", "ara", "era", "es", "as",
                "os", "an", "en", "ar", "er", "ir", "o", "a", "e", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def checar(base, rv, erros, avisos):
    trab = json.load(open(os.path.join(TRAB, base), encoding="utf-8"))
    caminho = os.path.join(ES, base)
    if not os.path.exists(caminho):
        erros.append(f"{base}: falta o arquivo")
        return 0
    with open(caminho, "rb") as fh:
        cru = fh.read()
    if cru.startswith(b"\xef\xbb\xbf") or b"\r\n" in cru:
        erros.append(f"{base}: use UTF-8 sem BOM e fim de linha LF")
    es = json.loads(cru.decode("utf-8-sig"))
    vpl = POR_CODIGO[base[3:6]][2]
    refnome = trab["ref_nome"]
    ids = [i["id"] for i in trab["itens"]]
    if [q.get("id") for q in es] != ids:
        erros.append(f"{base}: ids diferentes da fonte (ordem e quantidade devem ser iguais)")
        return 0
    for q, t in zip(es, trab["itens"]):
        qid = q["id"]
        extra = set(q) - CAMPOS
        if extra:
            erros.append(f"{qid}: campos a mais {sorted(extra)}")
        for c in ("question", "options", "correct", "lesson"):
            if c not in q:
                erros.append(f"{qid}: falta {c}")
        if not isinstance(q.get("options"), list) or len(q["options"]) != 3 or len(set(q["options"])) != 3:
            erros.append(f"{qid}: precisa de 3 opções diferentes")
            continue
        if q.get("correct") not in ("A", "B", "C"):
            erros.append(f"{qid}: correct deve ser A, B ou C")
            continue
        ref = q.get("ref", t["rv_ref"])
        if not ref.startswith(refnome + " "):
            erros.append(f"{qid}: ref deve começar com {refnome!r}")
            continue
        texto = versiculo(rv, vpl, ref[len(refnome) + 1:])
        if texto is None:
            erros.append(f"{qid}: ref {ref!r} não existe na RV1909 (veja aviso_numeracao no arquivo de trabalho)")
            continue
        if "aviso_numeracao" in t and "note" not in q:
            avisos.append(f"{qid}: tem aviso_numeracao; diga na note o que decidiu ({t['aviso_numeracao']})")
        tudo = " ".join([q.get("question", ""), *q["options"], q.get("lesson", "")])
        if PROIBIDO.search(tudo):
            erros.append(f"{qid}: palavra proibida: {PROIBIDO.search(tudo).group(0)!r}")
        if VOSOTROS.search(tudo):
            erros.append(f"{qid}: use 'ustedes', não {VOSOTROS.search(tudo).group(0)!r}")
        if PORTUGUES.search(tudo):
            erros.append(f"{qid}: letra do português ({PORTUGUES.search(tudo).group(0)!r}): {tudo!r}")
        if FORA.search(tudo):
            erros.append(f"{qid}: caractere fora do espanhol ({FORA.search(tudo).group(0)!r})")
        if VUESTRO.search(tudo):
            avisos.append(f"{qid}: forma de 'vosotros' ({VUESTRO.search(tudo).group(0)!r}); só se for palavra do "
                          f"versículo, senão use 'ustedes/su'")
        certa = q["options"]["ABC".index(q["correct"])]
        pv = {raiz(w) for w in palavras(texto)}
        if not ({raiz(w) for w in palavras(certa)} & pv):
            avisos.append(f"{qid}: resposta certa sem palavra do versículo: {certa!r} | {ref}")
    return len(es)


def main():
    rv = ler_rv()
    nomes = [a + ".json" for a in sys.argv[1:]] or sorted(os.path.basename(f) for f in glob.glob(os.path.join(TRAB, "*.json")))
    erros, avisos, n = [], [], 0
    for base in nomes:
        n += checar(base, rv, erros, avisos)
    for a in avisos:
        print("AVISO", a)
    for e in erros:
        print("ERRO", e)
    print(f"preguntas={n} erros={len(erros)} avisos={len(avisos)}")
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()
