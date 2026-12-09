# fontes/ — de onde vem cada arquivo (Preguntas Bíblicas, site em espanhol)

Copiado para dentro do repositório em 09/12/2026, para o projeto não depender de nenhuma pasta de fora.

| Arquivo | O que é | De onde veio |
|---|---|---|
| `rv1909-actualizada/rv1909-ortografia-actualizada_vpl.txt` | **Texto que o site usa desde a versão 1.1 (09/12/2026):** Reina-Valera 1909 com ortografia atualizada (só a grafia; mesmas palavras e versículos), CC0. Mesmo formato do VPL original. Veja `rv1909-actualizada/LEIA-ME.md`. | Projeto https://github.com/RomuloCSR/reina-valera-1909-ortografia-actualizada (commit 9d71ea1). |
| `rv1909/spaRV1909_vpl.txt` | Texto bíblico **Reina-Valera 1909** original em espanhol (dominio público), um versículo por linha: `GEN 1:1 texto`. Guardado só como referência desde a versão 1.1; nenhum script o lê. | Arquivo `spaRV1909_vpl.zip` baixado em 09/12/2026 de https://ebible.org/Scriptures/spaRV1909_vpl.zip (página https://ebible.org/find/details.php?id=spaRV1909). |
| `rv1909/spaRV1909_about.htm` | LEIA-ME de origem do eBible.org: "Santa Biblia - Reina Valera 1909", Public Domain / Dominio Público, data 2013-12-13. | Do mesmo zip. |
| `rv1909/signature.txt.asc` | Assinatura do eBible.org que veio no zip. | Do mesmo zip. |
| `pt-br/perguntas/NN-XXX.json` | As 1.338 perguntas completas do Quiz Bíblico ARC-1911 (pergunta, opções, resposta, versículo, texto, aprendizado). São a fonte da tradução. | Cópia de `perguntas/livros/` do repositório quiz-biblico-arc1911 (commit e480ea2). |
| `pt-br/livros/NN-XXX.json` | Só `id` e `versiculo` de cada pergunta (ordem e referência ARC-1911). | Cópia de `fontes/pt-br/livros/` do bible-quiz. |
| `pt-br/livros.js` | Lista dos 66 livros do site em português, com a pasta de cada livro (para o `hreflang`). | Cópia de `fontes/pt-br/` do bible-quiz. |
| `pt-br/paginas-quiz-biblico.txt` | Lista das páginas HTML do site em português (links e hreflang). | Cópia de `fontes/pt-br/` do bible-quiz. |
| `en/livros.js` | Lista dos 66 livros do site em inglês (bible-quiz), com a pasta de cada livro (para o `hreflang` en). | Cópia de `site/bible-quiz/dados/livros.js` do bible-quiz (10/12/2026). |
| `en/paginas-bible-quiz.txt` | Lista das páginas HTML do site em inglês (conferência do hreflang en). | Gerada da pasta `site/bible-quiz/` do bible-quiz (10/12/2026). |

## Contagem da Reina-Valera 1909 (arquivo VPL)

66 livros, 31.102 linhas de versículo (iguais à numeração da WEB em inglês), das quais 18 estão vazias
porque ali a RV1909 numera diferente e o texto foi para o versículo vizinho:
NUM 12:16, NUM 29:40, 1SA 23:29, 2SA 20:26, 2CH 33:25, JOB 35:16, JOB 38:39-41, JOB 40:20-24, HOS 11:12,
JON 1:17, ACT 19:41, 2CO 13:14. Versículos com texto: 31.084.

Se o quiz em português mudar (perguntas novas, ordem, pastas), copie de novo os arquivos de `pt-br/` e rode
`scripts/preparar_traducao.py`.

## Scripts

Todos adaptados para o espanhol: `livros_es.py`, `rv1909.py` (leitor do VPL), `preparar_traducao.py`,
`checar_traducao.py`, `amostra.py` (etapa 1) e `gerar_site.py`, `verificar_site.py`, `teste_navegador.js`,
`fazer_zip.py`, `listar_hreflang_pt.py` (etapa 4, site). `revisao_gpt.py` ainda é o do bible-quiz.
