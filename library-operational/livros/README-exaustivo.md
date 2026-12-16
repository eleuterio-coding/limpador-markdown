# Extrator integral de candidatos — RPG Extractor / Hub de RPG

## Finalidade

Varre os seis ZIPs personalizados já presentes no projeto, incluindo todas as partições de `registros.jsonl`, entidades mecânicas, tabelas, variantes, texto de capítulos e material suplementar. O código não acessa redes e **não publica** dados. Os três livros revisados de 2024 ficam separados dos três suplementos anteriores.

## Executar

```bash
python extrair_exaustivo_privado.py --zip-dir /caminho/privado/zip --output /caminho/privado/regras --review-dir /caminho/privado/auditoria
python auditar_cobertura_independente.py --zip-dir /caminho/privado/zip --output /caminho/privado/regras --review-dir /caminho/privado/auditoria
python -m unittest -v test_extrair_exaustivo_privado test_auditar_cobertura_independente
```

## Artefatos

- `CODIGO.json` — regras candidatas estruturadas nos campos `categoria`, `nome` e `regra`, sem páginas nem campos documentais.
- `CODIGO-revisar.json` — blocos que não podem ser aprovados automaticamente como regras. **Esta fila é necessária para alcançar completude sem alegações falsas.**
- `relatorio-auditoria.json`, `relatorio-cobertura-independente.json` — evidências locais de cobertura estrutural e lacunas.
- `CODIGO-auditoria-interna.json` — localizadores e hashes apenas para rastreamento privado; não distribuir nem importar.

## Limites importantes

A contagem de 100% de folhas textuais **representadas entre regras candidatas e pendências** prova que a varredura não descartou texto de capítulos nos campos suportados. Não prova que a íntegra da obra esteja materializada nos ZIPs, que o texto normativo tenha sido corretamente interpretado, que toda regra esteja individualizada nem que as fichas/tabelas possuam contratos de execução. A saída atual requer classificação dos pendentes, auditoria de equivalência mecânica, edição e testes de cenários/limites antes de integração ao Hub.

Os seis arquivos de origem são pacotes personalizados com status não homologado; os direitos e a consistência editorial de publicações comerciais não são atestados pelo algoritmo. A política de importação e produção do Hub não é alterada.