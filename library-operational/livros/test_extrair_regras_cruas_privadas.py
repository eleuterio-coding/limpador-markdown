"""Fixtures sintéticas: sem material editorial no repositório público."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from extrair_regras_cruas_privadas import run, scrub, plain, CODES


class TestRegrasCruas(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.sources={}
        for code in CODES:
            p=self.root/f'{code}-fixture.zip'
            records=[
                {'category':'spell','partition':'entidade_candidata','data':{'source':code,'name':'Magia Fictícia','page':42,'entries':['{@damage 2d6} pontos'],'referenceSources':['EXTERNAL']}},
                {'category':'monsterFluff','partition':'complemento','data':{'source':code,'name':'Lenda Fictícia','entries':['mito']}},
                {'category':'table','partition':'derivado_ou_demonstracao','data':{'caption':'Tabela de testes','rows':[['1','Make a DC 12 saving throw.']]}},
                {'category':'book-'+code.lower(),'partition':'livro_composto','data':{'bookData':[{'data':[{'type':'section','name':'Combate','entries':['You can make an attack.',{'type':'entries','name':'Teste','entries':['You must roll 1d20.']}]},{'type':'section','name':'Introduction','entries':['Story only.']}]}]}}
            ]
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('manifesto.json',json.dumps({'code':code,'bloquear_importacao':True}))
                z.writestr('rc4/diagnostico.json',json.dumps({'scope':{'publication':code}}))
                z.writestr('registros.jsonl','\n'.join(json.dumps(x) for x in records))
            self.sources[code]=p

    def test_seis_livros_sem_metadados_e_sem_lore(self):
        out=self.root/'saida'
        result=run(self.sources,out,self.root/'auditoria')
        self.assertEqual(set(result),set(CODES))
        for code in CODES:
            data=json.loads((out/f'{code}.json').read_text())
            self.assertEqual(len(data),4)
            txt=json.dumps(data,ensure_ascii=False)
            for key in ('"source"','"page"','referenceSources','Story only','monsterFluff','{@'):
                self.assertNotIn(key,txt)
            self.assertIn('2d6',txt)
        self.assertFalse(json.loads((self.root/'auditoria/auditoria-extracao.json').read_text())['XPHB']['integralmente_auditado'])
        review=json.loads((self.root/'auditoria/XPHB-revisar.json').read_text())
        self.assertTrue(any('Story only' in str(x) for x in review))
        self.assertFalse(any('Story only' in str(x) for x in data))
        self.assertIn('tabela',json.dumps(data,ensure_ascii=False).lower())

    def test_filtra_um_livro_e_validacao_de_gates(self):
        out=self.root/'saida'
        result=run(self.sources,out,selected=['TCE'])
        self.assertEqual(result,{'TCE':4})
        self.assertFalse((out/'XPHB.json').exists())
        with self.assertRaisesRegex(ValueError,'livro desconhecido'):
            run(self.sources,out,selected=['PHB'])
        with self.assertRaisesRegex(ValueError,'auditoria precisa'):
            run(self.sources,out,audit=out/'auditoria',selected=['TCE'])
        with zipfile.ZipFile(self.sources['TCE'],'a') as z:
            z.writestr('manifesto.json',json.dumps({'code':'TCE','bloquear_importacao':False}))
        with self.assertRaisesRegex(ValueError,'gate incompatível'):
            run(self.sources,out,selected=['TCE'])

    def test_limpa_metadados_recursivos_sem_remover_numeros(self):
        self.assertEqual(scrub({'page':50,'entries':[{'page':2,'text':'{@hit 7} {@damage 1d8+2}'}]}),{'entries':[{'text':'+7 1d8+2'}]})
        self.assertEqual(plain('{@spell Exemplo|XPHB}'), 'Exemplo')

if __name__=='__main__':unittest.main()
