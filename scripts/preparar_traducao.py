#!/usr/bin/env python3
"""Monta os arquivos de trabalho da tradução para o espanhol: _docs/trabalho/NN-XXX.json (um por livro).

Fonte das perguntas: fontes/pt-br/perguntas/NN-XXX.json (cópia dos 66 JSON completos do Quiz Bíblico ARC-1911).
Cada item traz a pergunta pt-BR, a mesma referência na Reina-Valera 1909 (rv_ref) e o versículo RV1909
copiado do arquivo baixado (rv_texto).

Numeração diferente: o arquivo RV1909 tem 18 versículos vazios (ex. JON 1:17). Neles a RV1909 numera diferente
da ARC: o texto passa para o versículo vizinho e o capítulo seguinte fica deslocado. Toda pergunta nesses
capítulos (e em Romanos 14 e 16, onde a doxologia muda de lugar) ganha "aviso_numeracao" e, quando achado
por palavras parecidas, "rv_sugestao_ref" / "rv_sugestao_texto". A lista vai para _docs/numeracao.md.
Só ajuda quem traduz; não muda nenhuma fonte.

Uso: python3 -B scripts/preparar_traducao.py
"""
import glob
import json
import os
import re

from livros_es import sem_acento
from rv1909 import RAIZ, POR_CODIGO, ler_rv, versiculo, vazios

JSONS = os.path.join(RAIZ, "fontes", "pt-br", "perguntas")
IDS = os.path.join(RAIZ, "fontes", "pt-br", "livros")
SAIDA = os.path.join(RAIZ, "_docs", "trabalho")
RELATORIO = os.path.join(RAIZ, "_docs", "numeracao.md")
RE_REF = re.compile(r"^(.+) (\d+):(\d+)(?:-(\d+))?$")
PAL = re.compile(r"[^\W\d_]+|\d+")


def raizes(t):
    """Começo (3 letras, sem acento) das palavras com 4+ letras: português e espanhol têm muitas em comum."""
    return {sem_acento(w.lower())[:3] for w in PAL.findall(t or "") if len(w) >= 4}


def parecido(pt, es):
    a = raizes(pt)
    return len(a & raizes(es)) / len(a) if a else 0.0


def capitulos_afetados():
    """{(código VPL, cap)}: capítulo com versículo vazio e o capítulo seguinte; mais Romanos 14 e 16."""
    out = {("ROM", 14), ("ROM", 16)}
    for vpl, c, _ in vazios():
        out.add((vpl, c))
        out.add((vpl, c + 1))
    return out


def candidatos(rv, vpl, cap, ini, fim):
    """Mesmo tamanho de trecho, até 6 versículos para trás ou para frente, também nos capítulos vizinhos."""
    n = fim - ini
    for c in (cap - 1, cap, cap + 1):
        v = 1
        while (vpl, c, v) in rv or (vpl, c, v + 1) in rv:
            perto = (c == cap and abs(v - ini) <= 6) or (c == cap - 1 and ini <= 6) or (c == cap + 1 and v <= 6)
            if perto:
                yield c, v, v + n
            v += 1


def cv_txt(c, a, b):
    return f"{c}:{a}" + (f"-{b}" if b != a else "")


def main():
    rv = ler_rv()
    afetados = capitulos_afetados()
    desloc = {}  # (VPL, cap): quantos versículos vazios no fim do capítulo
    for vpl_, c, v in vazios():
        if all((vpl_, c, x) not in rv for x in range(v, v + 10)):
            desloc[(vpl_, c)] = desloc.get((vpl_, c), 0) + 1
    os.makedirs(SAIDA, exist_ok=True)
    total, avisos = 0, []
    for caminho in sorted(glob.glob(os.path.join(JSONS, "[0-9][0-9]-*.json"))):
        base = os.path.basename(caminho)
        cod = base[3:6]
        n, _, vpl, nome, refnome = POR_CODIGO[cod]
        fonte = json.load(open(caminho, encoding="utf-8"))
        ids = json.load(open(os.path.join(IDS, base), encoding="utf-8"))
        if [(q["id"], q["versiculo"]) for q in fonte] != [(q["id"], q["versiculo"]) for q in ids]:
            raise SystemExit(f"{base}: perguntas diferentes de fontes/pt-br/livros (id ou versículo)")
        itens = []
        for q in fonte:
            m = RE_REF.match(q["versiculo"].replace("\u2013", "-").replace("\u2014", "-"))
            if not m:
                raise SystemExit(f"{q['id']}: referência inesperada {q['versiculo']!r}")
            cap, ini = int(m.group(2)), int(m.group(3))
            fim = int(m.group(4) or ini)
            cv = cv_txt(cap, ini, fim)
            texto = versiculo(rv, vpl, cv)
            item = {
                "id": q["id"],
                "pt_pergunta": q["pergunta"],
                "pt_opcoes": q["opcoes"],
                "pt_correta": q["correta"],
                "pt_versiculo": q["versiculo"],
                "pt_texto": q["texto"],
                "pt_aprendizado": q["aprendizado"],
                "rv_ref": f"{refnome} {cv}",
                "rv_texto": texto,
            }
            if texto is None or (vpl, cap) in afetados:
                nota = parecido(q["texto"], texto) if texto else 0.0
                # 1) Deslocamento conhecido: k versículos vazios no fim do capítulo anterior -> este capítulo
                #    começa k versículos depois na RV1909. Versículo vazio no fim -> vai para o capítulo seguinte.
                desl = None
                k = desloc.get((vpl, cap - 1), 0)
                if texto is None:
                    ult = max(v for (b, c, v) in rv if b == vpl and c == cap)  # último versículo com texto
                    if ini > ult:
                        desl = (cap + 1, ini - ult, fim - ult)
                elif k:
                    desl = (cap, ini + k, fim + k)
                elif desloc.get((vpl, cap)):
                    # vazio no fim deste capítulo e o seguinte não deslocado: o deslocamento é dentro dele (para trás)
                    j = desloc[(vpl, cap)]
                    desl = (cap, ini - j, fim - j) if ini > j else None
                melhor, mcv, mtxt = nota, None, None
                if desl:
                    t = versiculo(rv, vpl, cv_txt(*desl))
                    if t is not None and (texto is None or parecido(q["texto"], t) >= nota + 0.05):
                        melhor, mcv, mtxt = parecido(q["texto"], t), cv_txt(*desl), t
                # 2) Sem deslocamento claro: procura o versículo mais parecido ali perto (sinal forte só).
                if mcv is None:
                    for c, a, b in candidatos(rv, vpl, cap, ini, fim):
                        t = versiculo(rv, vpl, cv_txt(c, a, b))
                        if t is None or (c, a) == (cap, ini):
                            continue
                        s = parecido(q["texto"], t)
                        if s > melhor:
                            melhor, mcv, mtxt = s, cv_txt(c, a, b), t
                    if texto is not None and not (melhor >= 0.4 and melhor - nota >= 0.25):
                        mcv = None
            if (texto is None or (vpl, cap) in afetados) and (texto is None or mcv):
                inicio = f"Numeração diferente na RV1909 ({item['rv_ref']}" + \
                    (" não existe)." if texto is None else " é outro versículo).")
                if mcv:
                    mref = f"{refnome} {mcv}"
                    msg = f"{inicio} O texto parece estar em {mref}. Confira e, se for, use \"ref\": \"{mref}\"."
                    item["rv_sugestao_ref"] = mref
                    item["rv_sugestao_texto"] = mtxt
                else:
                    msg = f"{inicio} Ache o versículo à mão no arquivo RV1909."
                item["aviso_numeracao"] = msg
                avisos.append((q["id"], q["versiculo"], msg, round(nota, 2), round(melhor, 2)))
            itens.append(item)
        total += len(itens)
        with open(os.path.join(SAIDA, base), "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"livro_es": nome, "ref_nome": refnome, "itens": itens}, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    with open(RELATORIO, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# Numeração diferente (ARC-1911 x Reina-Valera 1909)\n\n")
        fh.write("Feito por scripts/preparar_traducao.py. Capítulos afetados: os que têm versículo vazio no arquivo "
                 "RV1909 e o capítulo seguinte, mais Romanos 14 e 16:\n\n")
        fh.write(", ".join(f"{v} {c}" for v, c in sorted(afetados)) + "\n\n")
        fh.write("Nesses capítulos, a pergunta ganha aviso quando o mesmo número não existe ou o versículo vizinho "
                 "(deslocado) fala do mesmo assunto que o texto ARC. A sugestão vem de palavras parecidas: o tradutor "
                 "confirma lendo os dois textos. Em todas as outras perguntas o tradutor também compara pt_texto "
                 "com rv_texto (como em HEB 1:1 no bible-quiz).\n\n")
        fh.write(f"Perguntas com aviso: {len(avisos)}\n\n"
                 "| id | ARC | aviso | parecido mesmo nº | parecido sugerido |\n|---|---|---|---|---|\n")
        for a in avisos:
            fh.write("| " + " | ".join(str(x) for x in a) + " |\n")
    print("livros", len(glob.glob(os.path.join(SAIDA, '*.json'))), "itens", total, "avisos_numeracao", len(avisos))
    for a in avisos:
        print("NUMERACAO", a[0], a[3], a[4], a[2])


if __name__ == "__main__":
    main()
