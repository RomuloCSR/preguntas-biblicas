#!/usr/bin/env python3
"""Mostra uma amostra de perguntas em espanhol com o versículo RV1909, para revisão humana.
Uso: python3 -B scripts/amostra.py [N] [semente]"""
import glob
import json
import os
import random
import sys

from rv1909 import RAIZ

TRAB = os.path.join(RAIZ, "_docs", "trabalho")
ES = os.path.join(RAIZ, "dados", "preguntas-es")
n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
todos, trocas = [], 0
for f in sorted(glob.glob(os.path.join(ES, "*.json"))):
    t = json.load(open(os.path.join(TRAB, os.path.basename(f)), encoding="utf-8"))["itens"]
    e = json.load(open(f, encoding="utf-8"))
    for a, b in zip(t, e):
        todos.append((a, b))
        trocas += a["pt_correta"] != b["correct"]
print(f"letra certa diferente da pt-BR: {trocas}")
for a, b in random.sample(todos, min(n, len(todos))):
    ops = " | ".join(("*" if "ABC"[i] == b["correct"] else "") + o for i, o in enumerate(b["options"]))
    print(f"\n{b['id']} {b.get('ref', a['rv_ref'])}: {b['question']}\n  {ops}\n  V: {a['rv_texto'][:300]}\n  L: {b['lesson']}")
