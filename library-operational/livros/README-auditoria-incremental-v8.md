# Auditoria incremental v8 — fórmulas, sem alteração dos dados v7

**Escopo:** auditoria de consistência aritmética dos seis ZIPs privados autorizados. O código foi acrescentado ao extrator existente, sem substituir pipelines anteriores.

- Fonte histórica: commit `2175255861aa9e3d81a00fe18fcf806f198d4552` na branch `dev/srd-5.2.1`.
- Inventário local dos arquivos fornecidos: **4.403 entidades-candidatas** nos registros brutos; não confundir com **12.461 candidatos atômicos da v7**.
- Resultado da execução local sobre seis ZIPs: **2.301 checagens**, 2.298 aritmeticamente compatíveis e três divergências candidatas, sem emenda automática.
- Oito testes sintéticos novos passaram localmente; o workflow inclui o módulo novo.
- O programa calcula médias exatas de dados, compara com valores fixos e detecta pares fixo/fórmula em ações e perigos. Rejeita ZIP com divergência CRC, código de fonte incorreto ou inventário bruto inconsistente.
- Sem os payloads privados da v7 montados, a fila oficial de **1.916 pendências** e **16 heranças externas** permanece inalterada. Não é autorizada homologação, importação, merge no Hub ou produção.
- Os seis JSONs de verificação, rastreabilidade por registro, hashes SHA-256 e os ZIPs derivados foram gerados apenas no ambiente privado de execução, nunca neste repositório.

**Reprodução local:** `python auditar_formulas_privadas_v8.py --zip-dir /caminho/seis-zips --output /novo/diretorio`. Acrescente `--v7 /diretorio/resultado-v7` se estiver disponível, para verificar SHA-256 e contagens antes de avançar. Esse comando gera artefatos **diagnósticos incrementais**, não seis JSONs finais homologados.

**Testes:** `python -m unittest -v test_auditar_formulas_privadas_v8`.

O procedimento não baixa conteúdo de terceiros e não emprega SRD, fontes externas nem regras de outra edição como substituto.
