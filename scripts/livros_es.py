"""Tabela dos 66 livros: código do arquivo pt-BR, código do arquivo VPL da Reina-Valera 1909, nome em espanhol.

Os códigos VPL são os do arquivo fontes/rv1909-actualizada/rv1909-ortografia-actualizada_vpl.txt (iguais aos do eBible.org).
O nome em espanhol é o usado no site e nas referências (ex.: "Génesis 1:27", "Salmos 23:1").
"""
import unicodedata

LIVROS = [
    # (n, código do JSON pt-BR, código VPL, nome em espanhol, nome na referência)
    (1, "GEN", "GEN", "Génesis", "Génesis"),
    (2, "EXO", "EXO", "Éxodo", "Éxodo"),
    (3, "LEV", "LEV", "Levítico", "Levítico"),
    (4, "NUM", "NUM", "Números", "Números"),
    (5, "DEU", "DEU", "Deuteronomio", "Deuteronomio"),
    (6, "JOS", "JOS", "Josué", "Josué"),
    (7, "JDG", "JDG", "Jueces", "Jueces"),
    (8, "RUT", "RUT", "Rut", "Rut"),
    (9, "1SA", "1SA", "1 Samuel", "1 Samuel"),
    (10, "2SA", "2SA", "2 Samuel", "2 Samuel"),
    (11, "1KI", "1KI", "1 Reyes", "1 Reyes"),
    (12, "2KI", "2KI", "2 Reyes", "2 Reyes"),
    (13, "1CH", "1CH", "1 Crónicas", "1 Crónicas"),
    (14, "2CH", "2CH", "2 Crónicas", "2 Crónicas"),
    (15, "EZR", "EZR", "Esdras", "Esdras"),
    (16, "NEH", "NEH", "Nehemías", "Nehemías"),
    (17, "EST", "EST", "Ester", "Ester"),
    (18, "JOB", "JOB", "Job", "Job"),
    (19, "PSA", "PSA", "Salmos", "Salmos"),
    (20, "PRO", "PRO", "Proverbios", "Proverbios"),
    (21, "ECC", "ECC", "Eclesiastés", "Eclesiastés"),
    (22, "SNG", "SOL", "Cantares", "Cantares"),
    (23, "ISA", "ISA", "Isaías", "Isaías"),
    (24, "JER", "JER", "Jeremías", "Jeremías"),
    (25, "LAM", "LAM", "Lamentaciones", "Lamentaciones"),
    (26, "EZK", "EZE", "Ezequiel", "Ezequiel"),
    (27, "DAN", "DAN", "Daniel", "Daniel"),
    (28, "HOS", "HOS", "Oseas", "Oseas"),
    (29, "JOL", "JOE", "Joel", "Joel"),
    (30, "AMO", "AMO", "Amós", "Amós"),
    (31, "OBA", "OBA", "Abdías", "Abdías"),
    (32, "JON", "JON", "Jonás", "Jonás"),
    (33, "MIC", "MIC", "Miqueas", "Miqueas"),
    (34, "NAM", "NAH", "Nahúm", "Nahúm"),
    (35, "HAB", "HAB", "Habacuc", "Habacuc"),
    (36, "ZEP", "ZEP", "Sofonías", "Sofonías"),
    (37, "HAG", "HAG", "Hageo", "Hageo"),
    (38, "ZEC", "ZEC", "Zacarías", "Zacarías"),
    (39, "MAL", "MAL", "Malaquías", "Malaquías"),
    (40, "MAT", "MAT", "Mateo", "Mateo"),
    (41, "MRK", "MAR", "Marcos", "Marcos"),
    (42, "LUK", "LUK", "Lucas", "Lucas"),
    (43, "JHN", "JOH", "Juan", "Juan"),
    (44, "ACT", "ACT", "Hechos", "Hechos"),
    (45, "ROM", "ROM", "Romanos", "Romanos"),
    (46, "1CO", "1CO", "1 Corintios", "1 Corintios"),
    (47, "2CO", "2CO", "2 Corintios", "2 Corintios"),
    (48, "GAL", "GAL", "Gálatas", "Gálatas"),
    (49, "EPH", "EPH", "Efesios", "Efesios"),
    (50, "PHP", "PHI", "Filipenses", "Filipenses"),
    (51, "COL", "COL", "Colosenses", "Colosenses"),
    (52, "1TH", "1TH", "1 Tesalonicenses", "1 Tesalonicenses"),
    (53, "2TH", "2TH", "2 Tesalonicenses", "2 Tesalonicenses"),
    (54, "1TI", "1TI", "1 Timoteo", "1 Timoteo"),
    (55, "2TI", "2TI", "2 Timoteo", "2 Timoteo"),
    (56, "TIT", "TIT", "Tito", "Tito"),
    (57, "PHM", "PHM", "Filemón", "Filemón"),
    (58, "HEB", "HEB", "Hebreos", "Hebreos"),
    (59, "JAS", "JAM", "Santiago", "Santiago"),
    (60, "1PE", "1PE", "1 Pedro", "1 Pedro"),
    (61, "2PE", "2PE", "2 Pedro", "2 Pedro"),
    (62, "1JN", "1JO", "1 Juan", "1 Juan"),
    (63, "2JN", "2JO", "2 Juan", "2 Juan"),
    (64, "3JN", "3JO", "3 Juan", "3 Juan"),
    (65, "JUD", "JUD", "Judas", "Judas"),
    (66, "REV", "REV", "Apocalipsis", "Apocalipsis"),
]


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def slug(nome):
    """Pasta do livro no site: "Génesis" -> "genesis", "1 Reyes" -> "1-reyes"."""
    return sem_acento(nome).lower().replace(" ", "-")
