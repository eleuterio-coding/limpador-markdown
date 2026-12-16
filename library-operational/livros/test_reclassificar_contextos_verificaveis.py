import json,tempfile,unittest
from pathlib import Path
from reclassificar_contextos_verificaveis import decide,process,digest

class TestReclassificacao(unittest.TestCase):
    def test_vinculo_unico_e_ambiguo(self):
        row={'categoria':'regra_de_capitulo','nome':'Special Senses','regra':'Blindsight'}
        self.assertEqual(decide(row,{'blindsight':['a']})[0],'rotulo_vinculado')
        self.assertEqual(decide(row,{'blindsight':['a','b']})[0],'revisao_pendente')
    def test_dial_panteao_e_creditos_sem_homologacao(self):
        def row(name,rule,category='regra_de_capitulo'):
            return {'categoria':category,'nome':name,'regra':rule}
        self.assertEqual(decide(row('Jared (as DM):','A die was rolled.'),{})[0],'transcricao_de_exemplo')
        self.assertEqual(decide(row('Lead Designers:','Test names.'),{})[0],'credito_editorial')
        self.assertEqual(decide(row('Test',{'name':'Test','domains':['Life']},'deity'),{})[0],'ficha_de_panteao')
        self.assertEqual(decide(row('Test',{'name':'Test','entries':['You can roll a die.']},'deity'),{})[0],'revisao_pendente')
    def test_conservacao_estrita(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/'candidates').mkdir();(root/'review').mkdir()
            candidate={'categoria':'condition','nome':'Blindsight','regra':{'entries':['See.']}}
            a={'categoria':'regra_de_capitulo','nome':'Special Senses','regra':'Blindsight'}
            b={'categoria':'regra_de_capitulo','nome':'Danger','regra':'A mysterious flame.'}
            (root/'candidates/XPHB.json').write_text(json.dumps([candidate]))
            (root/'review/XPHB-pendentes-restantes.json').write_text(json.dumps([a,b]))
            result=process(root/'candidates',root/'review',root/'out',codes=('XPHB',))
            self.assertEqual(result['XPHB']['reclassificados'],1)
            self.assertEqual(result['XPHB']['revisao_ativa'],1)
            entries=json.loads((root/'out/XPHB-contextos-classificados.json').read_text())
            self.assertEqual(entries[0]['candidato_referenciado'],digest(candidate))
            self.assertEqual(entries[0]['registro_integral'],a)
            self.assertEqual(json.loads((root/'out/XPHB-a-revisar.json').read_text()),[b])
if __name__=='__main__':unittest.main()
