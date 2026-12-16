import json
import tempfile
import unittest
from pathlib import Path
from auditar_semantica_unitaria_privada import digest,summarize
from consolidar_mais_regras_privadas import main_process,reject_metadata

class ConsolidationTest(unittest.TestCase):
    def test_admite_regra_tabela_e_fecha_identificador(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for name in ['initial','pending','decisions']:(root/name).mkdir()
            baseline=[{'categoria':'feat','nome':'A','regra':{'entries':['You gain a +1 bonus.']}}]
            pending=[{'categoria':'regra_de_capitulo','nome':'A','regra':'When you hit, deal 1d4 fire damage.'},
                     {'categoria':'tabela_de_capitulo','nome':'T','regra':{'colLabels':['d6','Prize'],'rows':[['1','Gold']]}},
                     {'categoria':'card','nome':'C','regra':{'type':'statblock','name':'C'}},
                     {'categoria':'regra_de_capitulo','nome':'Lore','regra':'A long and distant legend about a lonely hermit.'}]
            (root/'initial/XPHB.json').write_text(json.dumps(baseline))
            (root/'pending/XPHB-revisar.json').write_text(json.dumps(pending))
            decision=[{'digest':digest(x),'decisao':summarize(x)} for x in pending]
            (root/'decisions/XPHB-pendente-analise.json').write_text(json.dumps(decision))
            report=main_process(root/'initial',root/'pending',root/'decisions',root/'out',root/'audit',codes=('XPHB',))
            item=report['XPHB']
            self.assertEqual(item['novos_candidatos'],2)
            self.assertEqual(item['identificadores_encerrados'],1)
            self.assertEqual(item['pendentes_semanticos_restantes'],1)
            self.assertEqual(item['total_candidatos_consultivos'],3)
    def test_recusa_metadados_documentais(self):
        self.assertEqual(list(reject_metadata({'regra':{'source':'XPHB','page':123}})),['$/regra/source','$/regra/page'])

if __name__=='__main__':unittest.main()