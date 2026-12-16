# Extração privada de regras cruas — seis livros

Extensão do extrator existente em library-operational/livros/, sem novo motor nem alteração de SOURCE-POLICY.json. Lê somente os ZIPs personalizados fornecidos ao projeto; não baixa conteúdo do 5e.tools nem usa o site como fonte primária.

Livros permitidos: XPHB (Jogador 2024), XDMG (Mestre 2024), XMM (Monstros 2024), TCE (Tasha), MTF (Mordenkainen), XGE (Xanathar). Cada livro permanece em arquivo independente; edições não são misturadas.

## Executar

    python3 library-operational/livros/extrair_regras_cruas_privadas.py \
      --zip-dir /diretorio/privado/com-os-seis-zips \
      --output /diretorio/privado/de/regras \
      --audit-dir /diretorio/privado/de/auditoria

Use --book TCE para selecionar somente um livro; repita --book para vários. Sem filtro, processa os seis.

Cada CODIGO.json contém uma lista de {categoria, nome, regra}. A saída não contém campos de página, referência de origem, URL, hash ou localizador. Metadados e mídia são descartados recursivamente. A auditoria separada (opcional) contém contagens, hash das entradas e bloqueios operacionais.

A seleção cobre entidades mecânicas candidatas da camada entidade_candidata e fragmentos de capítulos por heurística textual. Exclui índices, adaptações externas, texto acessório e imagens. Fragmentos que não atendem ao critério permanecem pendentes de auditoria. NÃO declarar que todas as regras foram encontradas, corretamente classificadas ou homologadas. Os dados não são AST executável nem pacote importável no Hub. Não publicar dados de origem, saída ou auditoria no repositório público.

## Testes

    cd library-operational/livros
    python3 -m unittest -v test_extrair_regras_cruas_privadas

Testes usam exclusivamente fixtures sintéticas. Os seis ZIPs reais devem ser processados e verificados localmente, sem upload para o GitHub.


## Auditoria ampliada de completude estrutural (16/12/2026)

O exportador atualizado nao descarta silenciosamente paragrafos dos livros: cada
fragmento detectado segue para CODIGO.json (candidato) ou, quando --audit-dir
foi definido, CODIGO-revisar.json (pendente). A categoria de tabelas e variantes
fora da particao principal e examinada separadamente. Adapters derivados nao
sao promovidos.

Executar sobre os ZIPs privados:

    python3 library-operational/livros/extrair_regras_cruas_privadas.py \
       --zip-dir /local/privado/zips --output /local/privado/regras \
       --audit-dir /local/privado/auditoria

Auditoria independente folha a folha dos capitulos, sem dados no GitHub:

    PYTHONPATH=library-operational/livros python3 \
       library-operational/livros/auditar_cobertura_capitulos.py \
       --zip-dir /local/privado/zips --output /local/privado/regras \
       --review-dir /local/privado/auditoria

Um resultado de zero folhas nao representadas prova apenas cobertura textual
dentro do escopo materializado (saidas + revisao), nao inexistencia de regras
pendentes, interpretacao correta, disponibilidade integral de publicacoes ou
homologacao mecanica. Nao apagar a fila de revisao para apresentar 100%.
