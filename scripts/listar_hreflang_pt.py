#!/usr/bin/env python3
"""Lista (sem aplicar) as linhas hreflang que iriam no <head> de cada página do quiz-biblico.
Saída: _docs/hreflang-quiz-biblico.md. O dono decide se aplica."""
import os
import re

from web import RAIZ

SITE = os.path.join(RAIZ, "site", "bible-quiz")
linhas = ["# Linhas hreflang para o quiz-biblico (NÃO aplicadas; o dono decide)", "",
          "Cada página do quiz-biblico receberia, no <head>, as 3 linhas abaixo da sua página equivalente.", ""]
for d, _, fs in sorted(os.walk(SITE)):
    for f in sorted(fs):
        if not f.endswith(".html"):
            continue
        t = open(os.path.join(d, f), encoding="utf-8").read()
        alt = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', t))
        if "pt-BR" not in alt:
            continue
        pt = alt["pt-BR"]
        arq = pt.replace("https://www.biblialivre.app.br/", "") or "quiz-biblico/"
        linhas += [f"## {arq}", "```",
                   f'<link rel="alternate" hreflang="pt-BR" href="{pt}">',
                   f'<link rel="alternate" hreflang="en-US" href="{alt["en-US"]}">',
                   f'<link rel="alternate" hreflang="x-default" href="{alt["x-default"]}">', "```", ""]
with open(os.path.join(RAIZ, "_docs", "hreflang-quiz-biblico.md"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(linhas))
print(sum(1 for l in linhas if l.startswith("## ")), "páginas")
