"""Regressões sintéticas: regras 5e.tools não podem perder efeitos mecânicos."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from extrair_exaustivo_privado import process,render_string,clean

class TestPreservacaoMecanica(unittest.TestCase):
    def test_tags_documentais_preservam_efeitos(self):
        raw='{@h} {@hit 5} to hit. {@actSave dex} {@dc 16}. {@actSaveFail} {@damage 2d8}. {@actSaveSuccess} Half.'
        value=render_string(raw)
        for x in ('Hit:','+5','Saving Throw (DEX):','DC 16','Failed Save:','2d8','Successful Save:'):
            self.assertIn(x,value)

    def test_modificacoes_e_variantes_sem_perda(self):
        data={'name':'Fixture','source':'XDMG','page':5,
            '_copy':{'name':'Base','source':'XMM','_mod':{'trait':{'mode':'appendArr',
                'items':[{'entries':['1d4 temporary hit points.']}]}}},
            '_versions':[{'name':'Winged Fixture','source':'XDMG',
                          '_mod':{'speed':{'mode':'set','value':{'fly':30}}}}]}
        rule=clean(data)
        self.assertIn('heranca_de_regra_nao_resolvida',rule)
        self.assertIn('variantes_de_regra_nao_aplicadas',rule)
        text=json.dumps(rule)
        self.assertIn('1d4 temporary hit points',text)
        self.assertIn('fly',text)
        self.assertNotIn('"page"',text)
        self.assertNotIn('"source"',text)

    def test_carta_e_deck_sem_descarte(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);archive=root/'XDMG-fixture.zip'
            rows=[{'id':'data/book/book-xdmg.json#','path':'data/book/book-xdmg.json',
                'partition':'livro_composto','category':'book-xdmg',
                'data':{'bookData':[{'data':[{'name':'First','entries':['You can roll 1d4.']}]}]}},
                {'id':'data/decks.json#/card/0','path':'data/decks.json','pointer':'/card/0',
                'partition':'contexto_nao_classificado','category':'card',
                'data':{'name':'Balance','source':'XDMG','entries':['You can add 2 to a score.']}},
                {'id':'data/decks.json#/deck/0','path':'data/decks.json','pointer':'/deck/0',
                'partition':'contexto_nao_classificado','category':'deck',
                'data':{'name':'Deck','source':'XDMG','entries':['You can draw 1d4 cards.']}}]
            with zipfile.ZipFile(archive,'w') as z:
                z.writestr('manifesto.json',json.dumps({'code':'XDMG','bloquear_importacao':True}))
                z.writestr('rc4/diagnostico.json',json.dumps({'scope':{'publication':'XDMG'}}))
                z.writestr('registros.jsonl','\n'.join(json.dumps(r) for r in rows))
            report=process({'XDMG':archive},root/'out',root/'review')
            self.assertEqual(report['XDMG']['regras_candidatas'],3)
            rules=json.loads((root/'out/XDMG.json').read_text())
            self.assertEqual({x['categoria'] for x in rules},{'regra_de_capitulo','deck','card'})

if __name__=='__main__':unittest.main()
