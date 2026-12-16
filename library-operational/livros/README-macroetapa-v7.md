# Hub de RPG — Extrator dos seis livros: v7

**Estado em 16/12/2026:** execução das passagens e verificações concluída; **homologação semântica integral não concluída**.

## Escopo privado

Usar apenas os seis ZIPs autorizados XPHB, XDMG, XMM, TCE, MTF e XGE. Nenhuma fonte editorial é publicada no repositório. O código não baixa conteúdos externos e não libera importação no Hub.

## Reexecução

Com Python 3.13, a partir de `library-operational/livros`, gerar a extensão v7 usando o diretório privado da v6:

```sh
python executar_v7_privada.py --v6 /CAMINHO/RESULTADO-V6 --zip-dir /CAMINHO/SEIS-ZIPS --output /CAMINHO/RESULTADO-V7
```

O pipeline verifica os hashes dos seis JSONs v6 antes de executar, recupera regras estruturais, separa remissões, vincula blocos descritivos, conserva edições separadas e produz uma conciliação por **multiconjunto** de hashes. É interrompido com erro se houver perda, duplicação literal ou modificação inadvertida de origem.

## Medições reais da v7

| Código | Candidatos consultivos | Novos | Pendentes |
|---|---:|---:|---:|
| XPHB | 3.011 | 22 | 220 |
| XDMG | 3.194 | 39 | 745 |
| XMM | 2.350 | 0 | 108 |
| TCE | 1.426 | 33 | 266 |
| MTF | 1.251 | 0 | 484 |
| XGE | 1.229 | 8 | 93 |
| **Total** | **12.461** | **102** | **1.916** |

Dos 2.612 registros pendentes na v6, 102 viraram novos candidatos, 66 eram remissões comprovadas, 527 foram catalogados como contextos associados a entidades mecânicas, 1 como citação descritiva, e 1.916 exigem outra decisão semântica. A soma fecha **2.612** sem perda ou multiplicação. Textos descritivos foram preservados integralmente na auditoria privada; sua classificação não demonstra automaticamente que não contenham implicações mecânicas.

### Dependências

Das 16 heranças não materializadas, 2 são TCE, 13 MTF e 1 XGE, todas relacionadas a bases PHB/MM da edição anterior não presentes nos seis ZIPs. Os *deltas* locais foram preservados. É vedado substituir silenciosamente PHB/MM por XPHB/XMM.

A ficha **Stone Cursed (MTF)** apresenta PV fixos 19 e fórmula `3d8 + 4`; com Constituição 14, a fórmula coerente com os PV fixos seria `3d8 + 6`. A divergência permanece na fonte e a emenda é somente hipótese documentada.

### Testes e segurança

- 75 testes sintéticos CI aprovados: https://github.com/eleuterio-coding/rpg-extractor/actions/runs/49933724206
- Scope guard aprovado: https://github.com/eleuterio-coding/rpg-extractor/actions/runs/49933724136
- Não houve importação, deploy, publicação dos ZIPs ou homologação semântica fictícia.
- O checkpoint agregado sem payloads está em `auditoria-regras-seis-livros-v7-checkpoint.json`.

**Gates remanescentes:** revisão semântica dos 1.916 casos, comprovação dos contratos por efeito/exceção e completude editorial do material original, especialmente dos pacotes identificados como parciais. A biblioteca v7 é consultiva e não deve ser interpretada como a totalidade homologada das regras dos livros.
