# Macroetapa única — decisão preparatória O8 / O9 (12/12/2026)

**Resultado: O8 não aprovado; O9 bloqueada.** Esta é uma consolidação de evidências observadas, não homologação por contagem. Nenhum import, merge em main, deploy ou modificação de produção foi autorizado.

## Execução combinada das 11 frentes

| Frente | Evidência efetivamente verificada | O que impede o encerramento |
| --- | --- | --- |
| A — taxonomia | 159 ancoras reconciliadas | criterios bilaterais e decisao do destino modular |
| B — preflight_RC4 | 6 hashes iguais ao checkpoint privado anterior e 6 selos RC4 validos | manifesto SHA 19.2 original, snapshot RC4 compativel e decisao de gates |
| C — contrato | 7 arquivos de contrato e politica com blob identico nos dois repositorios | homologacao do contrato bilateral com dados de origem |
| D — autorizacao | testes de politica isolados existentes | confirmar regras/IAM e vinculos reais |
| E — integracao | infraestrutura consultiva isolada testada anteriormente | admissao de dados e escritor autorizado |
| F — testes | 13 casos locais novos e regressao negativa integrada ao workflow | regressao com dados homologados, navegador real, Firestore real |
| G — rollback | regressoes de reversao em ambiente descartavel registradas | ensaio de backup/restauracao no ambiente de homologacao |
| H — dados_reais | 6 ZIPs e 4403 ancoras integralmente recontados | homologacao documental/mecanica do recorte e revisoes |
| I — funcionalidades | 25 modulos e vinculos sinteticos preexistentes | teste normativo real em fichas, campanhas e combate |
| J — privacidade | arvores Git consultadas sem ZIP/PDF/JSONL e novo guard de nomes | auditoria de conteudo e permissoes reais, revogacao e negação |
| K — aceitacao | etapa O8/O9 formalizada; 9 gates O9 pendentes | decisao O8 favoravel, autorizacao explicita do usuario e decisao O9 separada |

## Reconciliação documental independente

- Seis ZIPs privados atuais; 1.211 arquivos internos com CRC confirmado.
- SHA-256, tamanhos e contagens dos seis ZIPs **coincidem com o relatório histórico `preflight19-2-resultado.json` recuperado do acervo do projeto** (6/6, zero divergências). O manifesto bruto original não foi materializado e a identidade comprovada não equivale a homologação.
- 4.403 entidades únicas recontadas; todas as 159 âncoras privadas pós-reimpressão reencontradas e conferidas com seus registros e categorias.
- Seis selos internos RC4 íntegros, **seis snapshots RC4 ausentes**; isto não certifica o protocolo nem libera a importação.
- Permanecem 47 auxiliares e 44 refinamentos anteriores; seis propostas M16 de reimpressão preservadas e cinco sugestões adicionais ainda sem promoção.

## Contrato bilateral e segurança

A política de fontes, plano de publicação, schema do contrato, taxonomia, validador e checkpoints comparados têm **blob Git idêntico** nas duas ramificações de desenvolvimento. A versão compartilhada continua candidata, não homologada.

O verificador `macroetapa-gate.mjs` e seus testes validam invariantes observáveis: 25 módulos, contagens, importação desligada, ausência de aprovação O8/O9 e recusa de declarações artificiais de homologação. O `public-asset-guard.mjs` rejeita nomes de arquivos como ZIP/PDF/JSONL de livros nos arquivos rastreados; **é apenas verificação de nomes**, não auditoria integral de conteúdo. Os testes foram rodados localmente com fixtures sintéticas, e a execução de CI vinculada aos commits deve ser consultada separadamente.

## Critérios sequenciais realmente necessários para O8/O9

1. Resolver escopo/edições e conflitos RC4 sem modificar selos históricos; os seis hashes históricos já conferem com o relatório preflight 19.2.
2. Fechar decisões taxonômicas que pertençam ao recorte a lançar; deixar os demais registros explicitamente segregados.
3. Homologar contrato, dados admitidos e fluxo de leitura/escrita autorizada, com privacidade e revisões.
4. Testar regras, conta Mestre/Jogador, privilégios reais, navegação, regressão, acessibilidade, backup e rollback.
5. Registrar decisão O8 favorável. **Somente depois** solicitar autorização expressa do responsável para O9. Publicação é ação futura separada, nunca consequência automática de CI verde.

Não se exigem todos os módulos ou todos os itens ambíguos para um recorte de piloto expressamente limitado; entretanto, as salvaguardas do recorte publicado continuam obrigatórias. A aprovação documental prévia do proprietário não equivale a homologação técnica.

Referências: `PLANO-PUBLICACAO.json`, `SOURCE-POLICY.json`, `prontidao-livros-checkpoint.json`, `etapa19-7-19-9-auditoria-159-checkpoint.json` e `macroetapa-11-frentes-checkpoint.json`.


## Atualização da autorização geral e testes de 12/12/2026

O responsável autorizou prosseguir com os trabalhos, inclusive a preparação de publicação. A autorização geral **não equivale a evidência técnica de homologação**. O8 segue não aprovada; O9 não pode ser executada enquanto faltar qualquer gate.

- Contrato bilateral: comparação imutável Hub ↔ Extractor em ambas as direções passou no CI, apenas com fixtures sintéticas.
- Nos seis ZIPs fornecidos: 4.403 identidades únicas, fonte e âncora corretas, 4.313 campos positivos de página declarada e 90 ausentes (45 XGE, 45 TCE). Nenhum ZIP inclui PDF. Página declarada não certifica fidelidade ao conteúdo.
- Causas RC4 no lote: seis snapshots ausentes e integridade de release divergente; revisão 1.9 bloqueada nos seis; cinco com escopo/contrato incompatível e contrato local exato ausente; três com edição não confirmada. Seis hashes e selos conferidos, sem remissão automática desses bloqueios.
- Regressões: workflow de consulta privada com 101 testes Python sintéticos por repositório incluindo o novo auditor de localizadores, política de fontes preservada e sem conteúdos dos livros no GitHub.
- Não há backend/IAM de produção ou ambiente autenticado real homologados por esta execução. Nenhuma alteração em Firebase ou no site público.

**Pendências bloqueantes:** validar o contrato nativo real e os snapshots sem falsificação; fechar escopo/edições dos ZIPs; demonstrar regras, isolamento Mestre/Jogador, revogação, persistência, testes normativos e rollback no recorte a lançar; obter decisão O8 favorável. A publicação O9 somente ocorre quando todos esses requisitos estiverem comprovados.

## Continuidade — ponte RC4 e laboratório (12/12/2026)

**Autorização geral recebida; O8 reprovada por requisitos pendentes; O9 não executável.** Nenhuma publicação, importação, merge ou alteração do ambiente definitivo foi feita.

- **Interoperabilidade atualizada**: workflows de laboratório usam o commit imutável `23d2e567aec3aa828a6bb0a34f6c64a6e4b70141` do Extractor. No Hub, os jobs `firebase-operacao`, `firestore-emulator`, `browser-isolated` e `regression` terminaram aprovados nessa revisão. Os casos cobrem Mestre/Jogador, acesso indevido, persistência em emulador, histórico, CAS, backup e reversão em instância descartável. Evidência: https://github.com/eleuterio-coding/teias-de-anansi/actions/runs/49043196173. **Isso não audita IAM nem Firestore de produção**.
- **RC4 sem falsificação**: seis ZIPs verificados, seis snapshots de entrada ausentes, três edições sem confirmação. Um contrato local 1.9 de XPHB coincide exatamente com seu escopo legado, mas autoriza apenas simulação e não resolve a revisão bloqueada. Cinco outros diagnósticos apontam escopo/contrato incompatível e ausência de contrato local exato. Nenhum snapshot foi criado a partir de schemas ou metadados.
- **Ponte de origem ZIP**: `library-operational/livros/preparar_ponte_zip_consultiva_privada.py` utiliza SHA do preflight, selo RC4 e identidades por caminho relativo/JSON Pointer. Não força páginas de PDF; não gera conteúdo importável. `contrato-livros/compatibilidade-rc4.mjs` compara os bloqueios legados com o contrato candidato. Essa ponte não constitui mudança/homologação do schema normativo bilateral.
- **Testes**: 34 casos Node de contrato por repositório e 106 testes Python de consulta privada por repositório, todos aprovados após a implantação das regressões. A correspondência de blobs do código, testes, política e schema foi verificada.
- **Fonte real**: a auditoria privada dos ZIPs continua fora do GitHub, sem conteúdo editorial. Os metadados de 4.403 entidades foram verificados; 90 não trazem página declarada, e os ZIPs não contêm PDFs. A ausência de PDF oficial não impede uma futura decisão sobre localizadores de JSON personalizado, mas exige contrato específico antes da homologação.
- **Pendências técnicas inalteradas**: snapshots RC4 legítimos, contrato nativo para o recorte de fontes personalizadas, revisão documental/mecânica e permissões reais, escrita autorizada, backup/restauração na homologação definitiva e decisão O8 aprovada.

O responsável não precisa reapresentar a autorização geral nesta continuidade. Ela não substitui a aceitação técnica nem autoriza publicar conteúdo privado.
