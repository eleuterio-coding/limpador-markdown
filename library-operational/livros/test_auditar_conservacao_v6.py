import json,tempfile,unittest
from pathlib import Path
from auditar_conservacao_v6 import digest,reconcile

class TestConservacaoV6(unittest.TestCase):
    def test_multiconjunto_sem_perda(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);v5=r/'v5';v6=r/'v6'
            for folder in ('baseline','revisao-bruta','auditoria/triagem'):
                (v5/folder).mkdir(parents=True)
            for folder in ('json-consultivos','auditoria-privada/recuperacoes','auditoria-privada/contextos'):
                (v6/folder).mkdir(parents=True)
            a={'categoria':'rule','nome':'A','regra':{'entries':['Test.']}}
            b={'categoria':'rule','nome':'B','regra':{'entries':['Another test.']}}
            (v5/'baseline/XPHB.json').write_text(json.dumps([a]))
            (v5/'revisao-bruta/XPHB-revisar.json').write_text(json.dumps([b]))
            (v5/'auditoria/triagem/XPHB-identificadores-sem-regra.json').write_text('[]')
            (v6/'json-consultivos/XPHB.json').write_text(json.dumps([a]))
            (v6/'auditoria-privada/recuperacoes/XPHB-pendentes.json').write_text(json.dumps([b]))
            (v6/'auditoria-privada/contextos/XPHB-contextos-classificados.json').write_text('[]')
            self.assertTrue(reconcile(v5,v6,('XPHB',))['XPHB']['conservacao_com_multiplicidades'])
            (v6/'auditoria-privada/recuperacoes/XPHB-pendentes.json').write_text('[]')
            self.assertEqual(reconcile(v5,v6,('XPHB',))['XPHB']['ausentes'],1)
    def test_interpolacao_local_controlada(self):
        a={'categoria':'item','nome':'X','regra':{'foo':3,'entries':['Gain {=foo} charges.'],'source':'XPHB'}}
        b={'categoria':'item','nome':'X','regra':{'foo':3,'entries':['Gain 3 charges.']}}
        self.assertEqual(digest(a),digest(b))

if __name__=='__main__':unittest.main()
