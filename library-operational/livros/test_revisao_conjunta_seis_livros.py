"""Testes sintéticos de revisão das duas frentes, sem dados dos livros."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from extrair_exaustivo_privado import CODES, clean
from revisao_conjunta_seis_livros import executar,herancas


class RevisaoConjuntaTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.fontes=self.root/'fontes'
        self.fontes.mkdir()
        for codigo in CODES:
            origem=[
                {'id':f'data/book/book-{codigo.lower()}.json#',
                 'path':f'data/book/book-{codigo.lower()}.json',
                 'partition':'livro_composto','category':'book-'+codigo.lower(),
                 'data':{'bookData':[{'data':[{'type':'section','entries':[
                     'You can use 1d4 charges for a special action.',
                     'A legend about the distant city.']}]}]}},
                {'id':'data/items.json#/item/0','path':'data/items.json','pointer':'/item/0',
                 'category':'item','partition':'entidade_candidata',
                 'data':{'source':codigo,'name':'Fixture Item','entries':[
                     'You can gain 2 temporary hit points.']}}
            ]
            with zipfile.ZipFile(self.fontes/(codigo+'-fixture.zip'),'w') as z:
                z.writestr('manifesto.json',json.dumps({'code':codigo,'bloquear_importacao':True}))
                z.writestr('rc4/diagnostico.json',json.dumps({'scope':{'publication':codigo}}))
                z.writestr('registros.jsonl','\n'.join(map(json.dumps,origem)))

    def test_cada_candidato_e_pendente_conferido(self):
        result=executar(self.fontes,self.root/'privado')
        self.assertEqual(set(result),set(CODES))
        for codigo in CODES:
            item=result[codigo]
            self.assertEqual(item['candidatos_conferidos'],2)
            self.assertEqual(item['pendencias_semanticas_restantes'],1)
            self.assertEqual(item['homologacoes_semanticas'],0)
            self.assertFalse(item['integracao_ao_hub_autorizada'])

    def test_rejeita_livro_ausente(self):
        (self.fontes/'TCE-fixture.zip').unlink()
        with self.assertRaisesRegex(ValueError,'exatamente um ZIP'):
            executar(self.fontes,self.root/'privado')

    def test_nao_perde_variantes_e_campos_novos(self):
        data={'name':'Test','source':'XDMG','page':99,
            '_versions':[{'name':'Variant','source':'XDMG','magicEffect':{'dc':17},
                         '_mod':{'attack':{'mode':'set','value':7}}}],
            '_copy':{'name':'Base','source':'XDMG',
                     '_templates':[{'name':'Template','source':'XDMG','params':{'level':5}}]}}
        out=clean(data)
        self.assertEqual(out['variantes_de_regra_nao_aplicadas'][0]['magicEffect']['dc'],17)
        self.assertEqual(out['heranca_de_regra_nao_resolvida']['modelos'][0]['params']['level'],5)
        self.assertNotIn('"source"',json.dumps(out))
        self.assertNotIn('"page"',json.dumps(out))


if __name__=='__main__':
    unittest.main()
