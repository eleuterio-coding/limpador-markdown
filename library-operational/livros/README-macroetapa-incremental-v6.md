# Macroetapa incremental v6 — seis fontes privadas

**Status:** conclusao da extensao estrutural e da triagem verificavel; homologacao semantica integral NAO concluida.

## Fontes
Somente os seis ZIPs privados do projeto. O programa compara SHA-256 das fontes com o checkpoint v5 e rejeita qualquer divergencia. Nao baixa livros nem publica os payloads.

## Executar

Na pasta `library-operational/livros`:

```sh
python executar_extensao_v6_privada.py --v5 /PASTA/RESULTADO-V5 --zip-dir /PASTA/ZIPS --output /PASTA/PRIVADA-V6
```

Os tres diretorios devem ser distintos. O resultado privado contem `json-consultivos/`, `auditoria-privada/`, `checkpoint-privado-v6.json`, `seis-livros-regras-consultivas-v6.zip` e `auditoria-privada-v6.zip`. Nada do material dos livros entra no GitHub.

## Execucao real em 2026-12-16

| Livro | Candidatos | Contextos reclassificados | Pendencias | Herancas locais | Herancas sem base |
|---|---:|---:|---:|---:|---:|
| XPHB | 2989 | 196 | 273 | 1 | 0 |
| XDMG | 3155 | 141 | 839 | 56 | 0 |
| XMM | 2350 | 16 | 505 | 340 | 0 |
| TCE | 1393 | 72 | 305 | 48 | 2 |
| MTF | 1251 | 77 | 578 | 88 | 13 |
| XGE | 1221 | 26 | 112 | 65 | 1 |
| **Total** | **12359** | **528** | **2612** | **598** | **16** |

Os 528 fragmentos incluem 233 rotulos ligados por nome unico a candidatos existentes, 123 falas de exemplos, 102 campos editoriais e 70 fichas de panteao sem texto normativo. Todos estao preservados na auditoria; nenhum foi contabilizado como regra validada. Quatro enunciados de operacoes foram adicionados como candidatos novos. A composicao por abreviacao exata resolveu mais uma heranca.

**Conservacao:** 12359 candidatos + 2612 revisoes ativas + 528 contextos + 68 registros sem corpo da v5 = 15567 registros da contabilidade original.

**Verificacao:** hashes dos seis ZIPs e seis JSONs v5 conferidos, 7996 verificacoes mecanicas deterministicas aprovadas e uma incongruencia numerica mantida na auditoria. Testes sintéticos de regressao executados no GitHub Actions.

## Bloqueios

- 2612 fragmentos ainda requerem revisao semantica.
- 16 herancas dependem de fontes ausentes. PHB/MM antigos nao podem ser substituidos silenciosamente pelas versoes de 2024.
- A construcao das 598 herancas e 90 variantes e sintatica; interacoes precisam de verificacao funcional.
- Os ZIPs nao provam completude editorial; XDMG e TCE estao marcados como parciais.
- Importacao no Hub, homologacao de todas as regras, deploy e publicacao de texto editorial permanecem bloqueados.

O criterio de encerramento integral continua exigindo evidencias semanticas por regra; nenhum indicador numerico isolado o substitui.

## Auditoria de conservacao final

O comando `auditar_conservacao_v6.py` faz segunda conferencia independente por *multiconjunto* de hashes apos a limpeza documental e a interpolacao local documentada. Resultado real: 15.567 registros da fonte extraida reconciliados entre candidatos, pendencias, contextos e registros sem corpo, **zero ausencias e zero excedentes**, nos seis livros. Os 12.359 candidatos finais tambem foram verificados contra os JSONs de origem. Os seis JSONs consultivos nao contem chaves de fonte ou pagina. A conferencia **nao** constitui prova de que cada regra foi interpretada corretamente.

Workflow de fixtures v6: [65 testes concluidos com sucesso](https://github.com/eleuterio-coding/rpg-extractor/actions/runs/49930198048).
