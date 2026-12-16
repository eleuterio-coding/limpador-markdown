"""Fixtures sintéticas para a macroetapa v7. Nao incluem texto dos livros."""
import json,tempfile,unittest
from pathlib import Path
from resolver_pendencias_com_evidencias_v7 import classify as first,signature,valid_table,execute as first_run
from recuperar_capacidades_e_progressao_v7 import classify as numeric
from vincular_contextos_mecanicos_v7 import classify as context
from resolver_citacoes_subclasses_v7 import classify as quote
from recuperar_procedimentos_documentais_v7 import check

class TestV7(unittest.TestCase):
    def test_cartas_regras_e_remissoes(self):
        card={'categoria':'card','nome':'Star','regra':{'name':'Star','set':'Deck','entries':['Increase a score by two.']}}
        self.assertEqual(first(card,{})[0],'novo_candidato')
        target={'categoria':'item','nome':'Example','regra':{'name':'Example','entries':['Function.']}}
        ref={'categoria':'card','nome':'Example','regra':{'name':'Example','tag':'item','type':'statblock'}}
        self.assertEqual(first(ref,{'Example':[target]})[0],'referencia_vinculada')
        self.assertEqual(first(ref,{'Example':[target,target]})[0],'revisao_semantica_pendente')
    def test_tabela_com_lacuna_bloqueia(self):
        a={'min':1,'max':50,'choose':{'fromMatching':{'rarity':'common'}}}
        b={'min':51,'max':100,'choose':{'fromMatching':{'rarity':'rare'}}}
        self.assertTrue(valid_table([a,b]))
        self.assertFalse(valid_table([a,{**b,'min':52}]))
    def test_titulo_dc(self):
        row={'categoria':'regra_de_capitulo','nome':'Intelligence (Investigation) DC 15',
             'regra':'A successful character gets a clue.'}
        state,_,_,meta=first(row,{})
        self.assertEqual(state,'novo_candidato');self.assertEqual(meta['cd'],15)
    def test_item_capacidade_e_falsos_positivos(self):
        row={'categoria':'regra_de_capitulo','nome':'Basket (4 SP)',
             'regra':'A basket holds up to 40 pounds.'}
        self.assertEqual(numeric(row),'limite_de_capacidade_de_recipiente')
        self.assertIsNone(numeric({**row,'nome':'Story'}))
    def test_fluff_com_mecanica_permanece(self):
        mechanical={'categoria':'monster','nome':'Fictional Monster','regra':{'hp':20}}
        flavor={'categoria':'monsterFluff','nome':'Fictional Monster',
                'regra':{'entries':['A very ancient monster lives in a cave.']}}
        flagged={'categoria':'monsterFluff','nome':'Fictional Monster',
                'regra':{'entries':['The monster uses a reaction to move.']}}
        self.assertIsNotNone(context(flavor,{'Fictional Monster':[mechanical]}))
        self.assertIsNone(context(flagged,{'Fictional Monster':[mechanical]}))
    def test_citacao_subclasse_nao_funde_edicoes(self):
        old={'categoria':'subclass','nome':'Test','regra':{'edition':'classic'}}
        newer={'categoria':'subclass','nome':'Test','regra':{'edition':'newer'}}
        flavor={'categoria':'subclassFluff','nome':'Test','regra':{'name':'Test',
            'entries':[{'type':'quote','entries':['A joke.'],'by':'Somebody'}]}}
        self.assertIsNotNone(quote(flavor,{'Test':[old]}))
        self.assertIsNone(quote(flavor,{'Test':[old,newer]}))
    def test_procedimento_sem_promover_qualquer_resumo(self):
        good={'categoria':'regra_de_capitulo','nome':'Step 2',
              'regra':'Identify the encounters you want to run, then categorize each one.'}
        bad={'categoria':'regra_de_capitulo','nome':'Step 2','regra':'The story concerns ancient ruins.'}
        self.assertTrue(check('XDMG',good));self.assertFalse(check('XDMG',bad))
    def test_persistencia_sem_perdas(self):
        with tempfile.TemporaryDirectory() as t:
            v6=Path(t)/'v6';out=Path(t)/'out'
            (v6/'json-consultivos').mkdir(parents=True)
            (v6/'auditoria-privada/recuperacoes').mkdir(parents=True)
            one={'categoria':'card','nome':'One','regra':{'name':'One','set':'Deck','entries':['An effect.']}}
            two={'categoria':'regra_de_capitulo','nome':'Description','regra':'An ancient garden.'}
            (v6/'json-consultivos/XDMG.json').write_text('[]')
            (v6/'auditoria-privada/recuperacoes/XDMG-pendentes.json').write_text(json.dumps([one,two]))
            result=first_run(v6,out,codes=('XDMG',))
            self.assertEqual(result['total']['novos'],1)
            self.assertEqual(result['total']['pendentes'],1)
            self.assertEqual(len(json.loads((out/'auditoria-privada/XDMG-decisoes.json').read_text())),2)
if __name__=='__main__':unittest.main()
