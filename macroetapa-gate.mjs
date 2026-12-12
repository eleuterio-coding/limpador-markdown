/** Checkpoint guard read-only: never admits, imports, deploys or approves O8/O9. */
export const IDS_O9 = Object.freeze([
  'etapas_19_7_a_19_9','escopo_e_fontes','homologacao_tecnica',
  'integracao_autorizada','seguranca_permissoes','testes_reais',
  'privacidade_e_conteudo','reversao','revisao_O8'
]);
export const FRENTES = Object.freeze([
  ['A','taxonomia','19.7–19.9: 159 residuais auditados, classificação inequívoca pendente'],
  ['B','integridade','Preflight histórico 19.2 e snapshots RC4 pendentes'],
  ['C','contrato','Contrato bilateral candidato, ainda não homologado'],
  ['D','autorizacao','Verificação das regras reais e dos vínculos de autenticação pendente'],
  ['E','integracao','Consulta/escritor real autorizados e transacionais pendentes'],
  ['F','regressao','Suítes sintéticas aprovadas, testes normativos de ponta a ponta pendentes'],
  ['G','recuperacao','Rollback e recuperação com políticas efetivas pendentes'],
  ['H','fontes_reais','Admissão técnica de recorte documental ainda pendente'],
  ['I','funcionalidade','Integração normativa com fichas, campanhas e combate pendente'],
  ['J','seguranca_real','Acessos de Mestre e Jogador em backend real pendentes'],
  ['K','aceitacao','Decisão O8 e autorização O9 pendentes']
]);

export function avaliarMacroetapa({politica, plano, taxonomia, auditoria, prontidao}) {
  const bloqueios = [];
  const exigir = (ok, id) => { if (!ok) bloqueios.push(id); };
  const politicaValida = !!politica && politica.mode === 'user-supplied-books-only'
    && politica.allowExternalDownloads === false
    && politica.allowPublicBookPayload === false
    && politica.importAllowed === false
    && politica.homologated === false
    && politica.productionAdapter === false
    && Array.isArray(politica.approvedSources) && politica.approvedSources.length === 0
    && Array.isArray(politica.excludedSources) && politica.excludedSources.includes('SRD');
  exigir(politicaValida, 'politica_inalterada_e_bloqueios_de_producao');
  const modulos = taxonomia?.modulos?.map(x => x?.id);
  exigir(taxonomia?.versao === 'hub-taxonomia/1.0-candidata' && Array.isArray(modulos)
    && modulos.length === 25 && new Set(modulos).size === 25
    && modulos.every((id,i) => id === 'M'+String(i+1).padStart(2,'0')), 'taxonomia_25_modulos_preservada');
  const base = auditoria?.base;
  const a = auditoria?.auditoria_reconciliada;
  const outros = a?.outros_40;
  const outrosTotal = outros && Object.values(outros).reduce(
    (total,value) => total + (Number.isInteger(value) ? value : NaN), 0);
  const contagensConferem = base?.entidades_origem === 4403
    && base?.candidatos_consultivos_19_6 === 4191
    && base?.definicoes_auxiliares_preservadas === 47 && base?.refinamentos_preexistentes_19_6 === 44
    && base?.residuais_19_6 === 165 && base?.propostas_M16_de_reimpressao_anteriores === 6
    && base?.residuais_apos_reimpressao === 159
    && 4191 + 47 + 165 === 4403
    && a?.tesouros_valorados === 102 && a?.gemas === 52 && a?.objetos_arte === 50
    && a?.municoes === 11 && a?.explosivos === 6 && outrosTotal === 40
    && 102 + 11 + 6 + outrosTotal === 159
    && a?.candidatos_novos_de_modulo_sem_promocao?.m16 === 4
    && a?.candidatos_novos_de_modulo_sem_promocao?.m15 === 1
    && a?.promocao_modular_nesta_etapa === 0;
  exigir(contagensConferem,'particao_4403_4191_47_165_e_159');
  const c = auditoria?.controles;
  exigir(c?.rc4_bloqueado === true && c?.importacao === false
    && c?.persistencia === false && c?.alteracao_producao === false
    && c?.execucao_mecanica === false && c?.homologacao === false
    && c?.publicacao === false && c?.o9_autorizacao_expressa_necessaria === true,
    'controles_rc4_e_privacidade');
  exigir(auditoria?.evidencias?.conferencia_com_preflight_historico_19_2
    === 'pendente_manifesto_privado_original', 'preflight19_2_nao_pode_ser_assumido');
  const requisitos = plano?.requisitos;
  exigir(plano?.etapa_final === 'O9' && plano?.estado === 'bloqueada'
    && plano?.aprovacao_expressa_do_responsavel === false
    && Array.isArray(requisitos) && requisitos.length === IDS_O9.length
    && requisitos.every((x,i) => x.id === IDS_O9[i] && x.estado === 'pendente'
      && Array.isArray(x.evidencias) && x.evidencias.length === 0),
    'O9_deve_permanecer_pendente');
  const op=plano?.operacoes_realizadas;
  exigir(op?.merge_main === false && op?.deploy === false
    && op?.publicacao === false && op?.importacao === false
    && op?.alteracao_producao === false,'nenhuma_operacao_de_producao_autorizada');
  exigir(prontidao?.homologado === false && prontidao?.bloquear_importacao === true
    && Array.isArray(prontidao?.gates)
    && prontidao.gates.some(x => x.prioridade === 'P0')
    && prontidao.gates.every(x => x.estado === 'parcial' || x.estado === 'aberto'),
    'gates_P0_P1_nao_homologados');
  return {
    formato:'hub-macroetapa-auditoria-readonly/1.0',
    estruturaVersionadaCoerente:bloqueios.length === 0,
    totalFrentes:FRENTES.length,
    frentes:FRENTES.map(([id,categoria,pendencia]) => ({id,categoria,pendencia,homologada:false})),
    requisitosO9Pendentes:IDS_O9.length,
    registrosAuditados:contagensConferem ? 159 : null,
    importacaoAutorizada:false,
    deployAutorizado:false,
    decisaoO8:'nao_aprovada',
    publicacaoO9:'nao_autorizada',
    bloqueios
  };
}
