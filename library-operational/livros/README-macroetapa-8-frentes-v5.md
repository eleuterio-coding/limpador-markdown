# Macroetapa integrada — auditoria privada dos seis livros (v5)

**Estado:** executada em 2026-12-16; exportação **consultiva**, sem homologação integral.

## Fonte autorizada

Somente os seis ZIPs personalizados XPHB, XDMG, XMM, TCE, MTF, XGE fornecidos no projeto. Nenhum download externo deve ser realizado. O material editorial e evidências detalhadas ficam fora do GitHub.

## Execução local

No diretório `library-operational/livros`:

```sh
python executar_macroetapa_privada.py --zip-dir /CAMINHO/DOS/ZIPS --output /DIRETORIO/PRIVADO
python -m unittest -q test_resolver_dependencias_privadas test_auditar_semantica_unitaria_privada test_consolidar_mais_regras_privadas test_verificar_tabelas_formulas_privadas test_materializar_parametros_locais
```

O comando lê todas as partições, analisa individualmente candidatos e fragmentos, localiza bases de heranças, compõe alterações e variantes em formato consultivo, preserva valores da fonte, executa verificações determinísticas, reconcilia cobertura estrutural e gera os seis JSONs em `json-consultivos/`. Auditorias, checkpoints detalhados e justificativas permanecem no diretório privado. A execução bloqueia publicação ou importação automática.

## Resultado da execução real v5

| Livro | Candidatos consultivos | Promovidos nesta macroetapa | Pendentes |
|---|---:|---:|---:|
| XPHB | 2.988 | 73 | 470 |
| XDMG | 3.153 | 192 | 982 |
| XMM | 2.350 | 126 | 521 |
| TCE | 1.392 | 75 | 378 |
| MTF | 1.251 | 91 | 655 |
| XGE | 1.221 | 102 | 138 |
| **Total** | **12.355** | **659** | **3.144** |

Resultados complementares: 68 registros sem corpo encerrados com critério estrito; 597 heranças `_copy` com base local composta sintaticamente; 90 variantes `_versions` reconstruídas; 19 parâmetros locais interpolados; 7.996 verificações determinísticas aprovadas, incluindo 577 tabelas de rolagem (17.182 resultados possíveis); uma incongruência numérica de PV mantida como pendência da fonte em MTF.

A conciliação das 22.229 unidades textuais de capítulos não identificou perdas estruturais. Isso **não** equivale a auditoria semântica ou prova de completude editorial.

## Gates não atendidos

- Faltam 3.144 decisões semânticas individuais.
- Há 17 heranças sem base local e falta comprovar o significado de todas as interações.
- Os pacotes declaram `rawIncluded=false`: não há prova de completude editorial integral. XDMG e TCE também estão rotulados como parciais.
- As seis exportações são **candidatos de consulta**, não coleções de regras integralmente homologadas para execução no motor.
- Não autorizar importação no Hub, produção, deploy ou publicação de conteúdos privados com base apenas nesta etapa.

## Rastreabilidade

O checkpoint agregado sem conteúdos editoriais está em `auditoria-regras-seis-livros-v5-checkpoint.json`; o checkpoint detalhado com SHA-256 de cada JSON é gerado no diretório privado. O workflow `Regras cruas privadas (fixtures)` passou 55 testes no run **49926942236**; o guard de escopo também passou (**49926942174**).

Fidelidade estrutural, interpretação semântica e prontidão de integração são estados distintos: aprovação de um não aprova os demais.
