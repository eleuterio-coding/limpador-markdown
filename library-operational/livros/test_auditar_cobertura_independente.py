"""Provas sintéticas de falha positiva/negativa do reconciliador."""
import tempfile
import unittest
import zipfile
import json
from pathlib import Path
from auditar_cobertura_independente import audit

class TestReconciliacao(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);(self.root/'out').mkdir();(self.root/'review').mkdir()
        z=self.root/'XPHB.zip'
        with zipfile.ZipFile(z,'w') as f:
            rec={'partition':'livro_composto','data':{'bookData':[{'data':[{'type':'section','name':'Title','entries':['Can strike.','Legend only.',{'type':'table','colLabels':['d4','Outcome'],'rows':[['1','Damage 1d4.']]}]}]}]}}
            f.writestr('registros.jsonl',json.dumps(rec))
        self.sources={'XPHB':z}
        self.candidates=[{'categoria':'regra_de_capitulo','nome':'Title','regra':'Can strike.'},{'categoria':'tabela_de_capitulo','nome':'Table','regra':{'colLabels':['d4','Outcome'],'rows':[['1','Damage 1d4.']]}}]
        self.review=[{'categoria':'regra_de_capitulo','nome':'Title','regra':'Legend only.'}]
        self.write()
    def write(self):
        (self.root/'out/XPHB.json').write_text(json.dumps(self.candidates))
        (self.root/'review/XPHB-revisar.json').write_text(json.dumps(self.review))
    def test_zero_lacunas_estruturais(self):
        x=audit(self.sources,self.root/'out',self.root/'review')
        self.assertEqual(x['XPHB']['folhas_sem_representacao'],0)
    def test_detecta_texto_perdido(self):
        self.review=[];self.write()
        x=audit(self.sources,self.root/'out',self.root/'review')
        self.assertEqual(x['XPHB']['folhas_sem_representacao'],1)
if __name__=='__main__':unittest.main()