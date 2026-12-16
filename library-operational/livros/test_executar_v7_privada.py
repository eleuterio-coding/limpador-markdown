"""Fim-a-fim sintético da macroetapa v7, sem dados editoriais dos livros."""
import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from resolver_pendencias_com_evidencias_v7 import CODES
from executar_v7_privada import run
class TestPipelineV7(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.v6=self.base/'v6'
        (self.v6/'json-consultivos').mkdir(parents=True)
        (self.v6/'auditoria-privada/recuperacoes').mkdir(parents=True)
        self.hashes={}
        for code in CODES:
            baseline=[{'categoria':'monster','nome':'Fixture Creature','regra':{'hp':{'average':20}}},
                      {'categoria':'item','nome':'Fixture Cloak','regra':{'entries':['Fixture item.']}}]
            review=[
                {'categoria':'card','nome':'Fixture Cloak','regra':{'name':'Fixture Cloak','type':'statblock','tag':'item'}},
                {'categoria':'card','nome':'Fictional Card','regra':{'name':'Fictional Card','set':'Fixture Deck','entries':['Gain one token.']}},
                {'categoria':'monsterFluff','nome':'Fixture Creature','regra':{'entries':['A mysterious creature lives in a ruined tower.']}},
                {'categoria':'regra_de_capitulo','nome':'Lore','regra':'An ancient kingdom is long forgotten.'}]
            target=self.v6/'json-consultivos'/f'{code}.json'
            target.write_text(json.dumps(baseline))
            self.hashes[code+'.json']=hashlib.sha256(target.read_bytes()).hexdigest()
            (self.v6/'auditoria-privada/recuperacoes'/f'{code}-pendentes.json').write_text(json.dumps(review))
        (self.v6/'checkpoint-privado-v6.json').write_text(json.dumps({
            'format':'hub-rpg-regras/6.0','sha256_json':self.hashes}))
    def test_pipeline_guarda_todos_registros(self):
        result=run(self.v6,self.base/'out')
        self.assertEqual(result['totais']['origens'],24)
        self.assertEqual(result['totais']['remissoes'],6)
        self.assertEqual(result['totais']['novos'],6)
        self.assertEqual(result['totais']['contextos'],6)
        self.assertEqual(result['totais']['pendentes'],6)
        self.assertFalse(result['gates']['importacao_hub'])
        for file in ('seis-livros-consulta-v7.zip','auditoria-privada-v7.zip'):
            with zipfile.ZipFile(self.base/'out'/file) as z:self.assertIsNone(z.testzip())
    def test_falha_com_hash_original_corrompido(self):
        (self.v6/'json-consultivos'/'MTF.json').write_text('[]')
        with self.assertRaisesRegex(ValueError,'Hash'):run(self.v6,self.base/'saida')
if __name__=='__main__':unittest.main()
