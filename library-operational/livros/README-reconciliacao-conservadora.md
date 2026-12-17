# RPG Extractor — reconciliação conservadora após o checkpoint v9

Este módulo complementa o pipeline existente de seis ZIPs privados personalizados. Não substitui nem republica a fonte. O programa **não busca dados externos**, não incorpora material SRD, não completa edições antigas, não autoriza importação no Hub e **não declara homologação semântica**.

## Entradas privadas

- Diretório `v9-final` de uma recuperação íntegra, com `json-consultivos/` e `auditoria-privada/`.
- `checkpoint-retomada-v9.json` com SHA-256 de cada JSON e ZIP autorizado.
- Diretório dos seis ZIPs originais autorizados.
- Arquivo de decisões privadas explícitas, uma decisão por registro e com hash da origem, sem publicá-lo no repositório.

## Processamento

- Confere hash SHA-256 de cada ZIP e JSON de entrada, contagem de pendências e formato do checkpoint.
- Confronta **todos os localizadores de cada fragmento pendente** com o conteúdo original do ZIP.
- Identifica vínculos **somente por igualdade integral de texto** a um único candidato na mesma publicação, sem usar aproximação de títulos ou de linguagem natural.
- Promove registros apenas se houver decisão curada explícita, rastreabilidade de origem e ausência de duplicação literal.
- Conserva o multiconjunto integral de registros da fila anterior, com três destinos: candidato, vínculo comprovado ou pendente.
- Grava os seis JSONs apenas de forma incremental e gera auditoria privada e checkpoint com hashes.

## Execução

```sh
python reconciliar_lote_privado.py \
  --v9 /caminho/v9-final \
  --checkpoint /caminho/checkpoint-retomada-v9.json \
  --zip-dir /caminho/seis-zips \
  --decisoes /caminho/decisoes-privadas.json \
  --output /novo/diretorio/v9-lote-01
```

### Testes

```sh
python -m unittest -v test_reconciliar_lote_privado
```

## Estado observado da execução privada de 17/12/2026

- Antes: **12.479** candidatos e **1.889** pendências.
- Decisões de promoção por evidência: **21**.
- Vínculos integrais únicos a candidatos existentes: **41**.
- Depois: **12.500** candidatos e **1.827** pendências.
- 109 testes sintéticos da suíte local, incluindo 11 novos, aprovados; auditoria independente com 36 verificações adicionais.

**Aprovação sintética não demonstra cobertura integral de regras.** As heranças históricas, inconsistências numéricas e lacunas de completude editorial permanecem abertas. Nenhum conteúdo editorial, auditoria privada ou decisões curadas é publicado aqui.