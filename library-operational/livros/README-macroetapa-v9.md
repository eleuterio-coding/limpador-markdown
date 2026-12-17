# RPG Extractor — retomada e auditoria incremental v9

Este módulo **acrescenta** decisões comprovadas a uma biblioteca consultiva privada recuperada pelo código já existente; não substitui nem apaga as etapas v5–v8. Nenhum conteúdo editorial ou decisão privada foi enviado ao GitHub.

## Execução apenas sobre os seis ZIPs privados autorizados

```bash
python executar_macroetapa_privada.py --zip-dir /ZIPS --output /PRIVADO/v5
python executar_extensao_v6_privada.py --v5 /PRIVADO/v5 --zip-dir /ZIPS --output /PRIVADO/v6
python executar_v7_privada.py --v6 /PRIVADO/v6 --zip-dir /ZIPS --output /PRIVADO/v7
python executar_v9_privada.py --v7 /PRIVADO/v7 --v6 /PRIVADO/v6 --v5 /PRIVADO/v5 --zip-dir /ZIPS --decisions /PRIVADO/curadoria-v9.json --output /PRIVADO/v9
```

A entrada `curadoria-v9.json` deve ser mantida **somente em armazenamento privado**. Contém hashes de registros de origem, suas decisões e o conteúdo derivado; o programa rejeita decisões não vinculadas aos hashes da biblioteca privada. `v9` deve ser um diretório novo e vazio; todos os arquivos anteriores são somente leitura.

## Reconstrução e resultados locais reais

- v5: 12.355 candidatos e 3.144 pendências.
- v6: 12.359 candidatos e 2.612 pendências.
- v7: 12.461 candidatos e 1.916 pendências (mesmas contagens do checkpoint histórico, sem hash histórico privado para comparação byte a byte).
- v9: 12.479 candidatos e 1.889 pendências: **18 promoções por evidência textual**, **9 fragmentos associados a entidades já presentes**; nenhum fragmento perdido.
- Os 1.916 registros pendentes de origem receberam decisões e localizadores individuais em auditoria privada; 24 têm múltiplos localizadores correspondentes, sem vínculo arbitrário a somente um deles.
- Metadado editorial `edition` retirado de 237 registros da exportação para implementação e preservado em auditoria; não se misturam as edições dos livros.
- 16 heranças históricas continuam não homologadas: 13 bases ausentes, 3 presentes apenas como materializações legadas não normativas nos ZIPs; **nenhuma** base de SRD, MM/PHB anteriores ou edição 2024 foi promovida silenciosamente.
- Revisão aritmética da biblioteca: 7.996 checagens aprovadas na gramática implementada, uma discrepância numérica já conhecida preservada; a auditoria v8 anterior também identificou outras duas divergências de dano/armadilha.
- Os seis ZIPs não garantem completude editorial; seus rótulos de idioma e unidades não substituem a verificação de conteúdo. XDMG e TCE continuam declarados parciais.
- 98 testes sintéticos locais executados (83 anteriores mais 15 testes v9), sem homologação automática.

## Integridade e segurança

O código valida hashes dos seis ZIPs, dos seis JSONs v6 e v7, além de conservação entre v6 e v7; verifica o livro composto e as remissões por identidade. Os seis JSONs v9 e o checkpoint têm SHA-256 verificados, com reexecução idêntica. Todas as decisões mantém `homologacao_semantica_integral = false`, `completude_editorial = false`, `importacao_hub = false` e `deploy = false`.

**Proibido** distribuir os ZIPs, JSONs dos livros e dossiês sem controle de acesso. Este repositório hospeda exclusivamente código reproduzível, fixtures sintéticas e resumo agregado de resultados.