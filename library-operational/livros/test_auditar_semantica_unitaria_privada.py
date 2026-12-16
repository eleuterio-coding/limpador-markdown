import json
import tempfile
import unittest
from pathlib import Path
from auditar_semantica_unitaria_privada import indicators,summarize,process

class SemanticAuditTest(unittest.TestCase):
    def test_regras_numericas_condicoes_e_dados(self):
        item={'categoria':'regra_de_capitulo','nome':'Falling','regra':
            'If a creature falls, it takes 2d6 damage unless it succeeds on a DC 15 saving throw.'}
        x=summarize(item)
        self.assertEqual(x['natureza_detectada'],'mecanica_candidata')
        signals=x['evidencias_sintaticas'][0]['sinais']
        for key in ['dados','excecao','gatilho','salvaguarda','dano_pv']:
            self.assertIn(key,signals)
        self.assertFalse(x['homologacao_semantica'])
    def test_regras_geometria_e_progressao_sem_dados(self):
        self.assertEqual(summarize({'categoria':'regra_de_capitulo','regra':
            'Each square represents 5 feet.'})['natureza_detectada'],'mecanica_candidata')
        self.assertEqual(summarize({'categoria':'regra_de_capitulo','regra':
            'The training time is reduced by a number of workweeks equal to a modifier.'})['natureza_detectada'],'mecanica_candidata')
    def test_tabela_sem_dados_e_tabela(self):
        x=summarize({'categoria':'tabela_de_capitulo','regra':{'colLabels':['Item','Price'],'rows':[['Torch','1 cp']]}})
        self.assertEqual(x['natureza_detectada'],'tabela_consultiva_ou_mecanica')
    def test_identificador_sem_regra(self):
        x=summarize({'categoria':'card','regra':{'name':'Card','type':'statblock'}})
        self.assertEqual(x['natureza_detectada'],'somente_identificador')
    def test_nao_perde_conteudo_misto(self):
        x=summarize({'categoria':'monsterFluff','regra':{'entries':['A historic tale','When you hit, deal 3d8 fire damage.']}})
        self.assertEqual(x['natureza_detectada'],'mecanica_candidata')
        self.assertEqual(x['contagens']['folhas_textuais'],2)
    def test_audita_todos_os_itens_e_nao_homologa(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for dir in ['out','pending']:(root/dir).mkdir()
            item={'categoria':'regra_de_capitulo','nome':'A','regra':'When you hit, deal 1d6 damage.'}
            (root/'out/XPHB.json').write_text(json.dumps([item]))
            (root/'pending/XPHB-revisar.json').write_text(json.dumps([{'categoria':'deity','nome':'A','regra':{'name':'A','pantheon':'Any'}}]))
            stats=process(root/'out',root/'pending',root/'audit',codes=('XPHB',))
            self.assertEqual(stats['XPHB']['total_candidata'],1)
            self.assertEqual(stats['XPHB']['total_pendente'],1)
            self.assertFalse(stats['XPHB']['revisao_semantica_integral_concluida'])

if __name__=='__main__':unittest.main()