"""Testes sintéticos sem vazamento de dados privados."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from extrair_exaustivo_privado import process, clean, walk_book, classify_record, CODES

class TestExaustivo(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.archives={}
        for code in CODES:
            path=self.base/(code+'-fixture.zip')
            records=[
              {'id':'r1','path':'data/spells.json','pointer':'/spell/0','partition':'entidade_candidata','category':'spell','data':{'name':'Teste sintético','source':code,'page':52,'entries':['Make a DC 15 saving throw.'],'roll':'2d8','nested':{'page':3,'damage':'1d6'}}},
              {'id':'r2','path':'data/tables.json','pointer':'/table/0','partition':'derivado_ou_demonstracao','category':'table','data':{'caption':'Tabela mecanica','colLabels':['d4','Effect'],'rows':[['1','You can move 10 ft.']],'page':6}},
              {'id':'r3','path':'data/book.json','pointer':'','partition':'livro_composto','category':'book-'+code.lower(),'data':{'bookData':[{'data':[{'type':'section','name':'Combate','entries':['You can attack once.','A mysterious town.',{'type':'table','caption':'Efeitos','colLabels':['1d6','Resultado'],'rows':[['1','Deal 1d6 damage.']]}, {'type':'entries','name':'Exceção','entries':['Unless you are incapacitated, you may act.']}]}]}]}},
              {'id':'r4','path':'data/book.json','pointer':'/other','partition':'adaptador_foundry','category':'spell','data':{'name':'Duplicata','source':code}},
            ]
            with zipfile.ZipFile(path,'w') as z:
                z.writestr('manifesto.json',json.dumps({'code':code,'bloquear_importacao':True}))
                z.writestr('rc4/diagnostico.json',json.dumps({'scope':{'publication':code}}))
                z.writestr('registros.jsonl','\n'.join(json.dumps(r) for r in records))
            self.archives[code]=path
    def test_seis_livros_e_auditoria(self):
        report=process(self.archives,self.base/'saida',self.base/'auditoria')
        self.assertEqual(len(report),6)
        for code in CODES:
            entries=json.loads((self.base/'saida'/f'{code}.json').read_text())
            pend=json.loads((self.base/'auditoria'/f'{code}-revisar.json').read_text())
            self.assertEqual(report[code]['registros_inspecionados'],4)
            self.assertEqual(report[code]['fragmentos_livro_inspecionados'],4)
            self.assertEqual(len(pend),1)
            text=json.dumps(entries,ensure_ascii=False)
            for forbidden in ('"source"','"page"','"referenceSources"','"href"'):
                self.assertNotIn(forbidden,text)
            self.assertIn('1d6',text)
            self.assertFalse(report[code]['homologacao_integral'])
    def test_recursao_sem_perder_tabela_ou_condicao(self):
        blocks=list(walk_book({'name':'Capítulo','entries':['Unless X, do Y.','Purely imaginary.',{'type':'table','rows':[['1','roll 2d6']],'colLabels':['d4','Result']}]}))
        self.assertEqual(len(blocks),3)
        self.assertEqual(blocks[0][-1],'candidata')
        self.assertEqual(blocks[1][-1],'revisar')
        self.assertEqual(blocks[2][0],'tabela')
    def test_politica_sem_fontes_externas(self):
        self.assertEqual(classify_record({'partition':'fragmento_fonte_secundaria','category':'spell','data':{}})[0],'excluido')
        self.assertEqual(clean({'page':1,'entries':[{'source':'XPHB','damage':3}]}),{'entries':[{'damage':3}]})
        with self.assertRaisesRegex(ValueError,'separada'):
            process(self.archives,self.base/'saida',self.base/'saida'/'auditoria')

if __name__=='__main__':unittest.main()