#!/usr/bin/env python3
"""Lista (sem aplicar) as linhas hreflang que iriam no <head> de cada página do quiz-biblico e do bible-quiz
para apontar para a página equivalente do Preguntas Bíblicas. Saída: _docs/hreflang-outros-sites.md.
NÃO mexe nos outros sites: o dono decide se aplica."""
import os
import re

from rv1909 import RAIZ

SITE = os.path.join(RAIZ, "site", "preguntas-biblicas")
linhas = ["# Linhas hreflang 'es' para o quiz-biblico e o bible-quiz (NÃO aplicadas; o dono decide)", "",
          "Cada página do quiz-biblico (pt-BR) e do bible-quiz (en) receberia, no <head>, a linha 'es' abaixo.", ""]
for d, _, fs in sorted(os.walk(SITE)):
    for f in sorted(fs):
        if not f.endswith(".html"):
            continue
        t = open(os.path.join(d, f), encoding="utf-8").read()
        alt = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', t))
        if "pt-BR" not in alt:
            continue
        linhas += [f"## {alt['pt-BR']}", f"## {alt['en']}", "```",
                   f'<link rel="alternate" hreflang="es" href="{alt["es"]}">', "```", ""]
os.makedirs(os.path.join(RAIZ, "_docs"), exist_ok=True)
with open(os.path.join(RAIZ, "_docs", "hreflang-outros-sites.md"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(linhas))
print(sum(1 for l in linhas if l.startswith("```<") or l.startswith("<link")), "páginas")
