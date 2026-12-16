"""Testes da auditoria por endereço; somente dados sintéticos."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from extrair_exaustivo_privado import process
from auditar_unidades_independente import audit_one

class TestAuditoriaPorLocalizador(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.archive=self.root/'XPHB-fixture.zip'
        self.out=self.root/'out'
        self.review=self.root/'audit'
        book={'bookData':[{'data':[{'type':'section','name':'Exemplo','entries':[
            'You can make an attack.',
            {'type':'entries','name':'Repetido','entries':['You can make an attack.']},
            {'type':'tableGroup','name':'Grupo','tables':[
                {'type':'table','caption':'Tabela','colLabels':['d4','Efeito'],
                 'rows':[['1','Deal 1d4 damage.']]}]},
            {'type':'entries','name':'Opção','entriesHigherLevel':['DC 15 save.']},
            {'type':'entries','name':'Interface','data':{
                'variantRuleInclude':{'ruleType':'V'},'quickref':3}},
            {'type':'entries','name':'Outro','entries':['Text without rule markers.'],
             'unexpectedContent':'Hidden mechanical instruction.'}
        ]}]}]}
        rec={'id':'a','path':'data/book/book-xphb.json','pointer':'',
             'partition':'livro_composto','category':'book-xphb','data':book}
        with zipfile.ZipFile(self.archive,'w') as z:
            z.writestr('manifesto.json',json.dumps({'code':'XPHB','bloquear_importacao':True}))
            z.writestr('rc4/diagnostico.json',json.dumps({'scope':{'publication':'XPHB'}}))
            z.writestr('registros.jsonl',json.dumps(rec))
        process({'XPHB':self.archive},self.out,self.review)

    def test_detecta_conteudo_ignorado(self):
        r=audit_one('XPHB',self.archive,self.out,self.review)
        self.assertEqual(r['contagem']['falhas_de_reconciliacao'],1)
        self.assertTrue(any('unexpectedContent' in x['ponteiro'] for x in r['pendencias']))
        self.assertFalse(r['certificacao_semantica'])

    def test_tabelas_e_campos_aninhados_conservados(self):
        data=json.loads((self.out/'XPHB.json').read_text())
        text=json.dumps(data,ensure_ascii=False)
        self.assertIn('Deal 1d4 damage.',text)
        self.assertIn('DC 15 save.',text)
        self.assertNotIn('variantRuleInclude',text)

    def test_nao_oculta_perda_em_texto_repetido(self):
        p=self.review/'XPHB-auditoria-interna.json'
        entries=json.loads(p.read_text())
        pointer='data/book/book-xphb.json#/bookData/0/data/0/entries/1/entries/0'
        entries=[x for x in entries if x.get('anchor')!=pointer]
        p.write_text(json.dumps(entries))
        r=audit_one('XPHB',self.archive,self.out,self.review)
        self.assertGreaterEqual(r['contagem']['falhas_de_reconciliacao'],2)
        self.assertTrue(any(x['tipo']=='sem_ancora' for x in r['pendencias']))

    def test_bloco_corrompido_bloqueia(self):
        p=self.out/'XPHB.json'
        entries=json.loads(p.read_text())
        entries.pop()
        p.write_text(json.dumps(entries))
        with self.assertRaisesRegex(ValueError,'saída ausente'):
            audit_one('XPHB',self.archive,self.out,self.review)

if __name__=='__main__':
    unittest.main()
