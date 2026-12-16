"""Garantias: nenhum pendente é perdido, promovido ou marcado como homologado."""
import json
import tempfile
import unittest
from pathlib import Path
from priorizar_pendencias_privadas import classify,triage

class TestTriagem(unittest.TestCase):
    def test_prioridades_conservadoras(self):
        self.assertEqual(classify({'categoria':'monsterFluff','regra':{'entries':['DC 16 saving throw.']}})[0],'alta')
        self.assertEqual(classify({'categoria':'tabela_de_capitulo','regra':{'rows':[['1','Creature trait']]}})[0],'alta')
        self.assertEqual(classify({'categoria':'regra_de_capitulo','regra':'Adventure preparation requires conversation.'})[0],'media')
        self.assertEqual(classify({'categoria':'regra_de_capitulo','regra':'A mythic legend about a forest.'})[0],'baixa')

    def test_preserva_cada_pendente_sem_certificar(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'entrada').mkdir()
            items=[{'categoria':'regra_de_capitulo','nome':'A','regra':'A mythic forest.'},
                   {'categoria':'tabela_de_capitulo','nome':'B','regra':{'rows':[[1,'One']]}}]
            (root/'entrada/XPHB-revisar.json').write_text(json.dumps(items))
            report=triage(root/'entrada',root/'saida',('XPHB',))
            self.assertEqual(report['XPHB']['total_revisao'],len(items))
            self.assertFalse(report['XPHB']['revisao_semantica_concluida'])
            rows=json.loads((root/'saida/XPHB-fila-priorizada.json').read_text())
            self.assertEqual({json.dumps(x['candidato_original'],sort_keys=True) for x in rows},
                             {json.dumps(x,sort_keys=True) for x in items})
            self.assertTrue(all(x['estado']=='revisao_semantica_pendente' for x in rows))

if __name__=='__main__':
    unittest.main()
