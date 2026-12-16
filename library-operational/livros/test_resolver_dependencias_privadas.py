import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from copy import deepcopy
from resolver_dependencias_privadas import apply_mod,resolve_record,select_base,analyze_book,variants_of

class ResolverTest(unittest.TestCase):
    def test_lista_edicao_e_renomeacao(self):
        data={'action':[{'name':'Claw','entries':['Hit: 5 damage.']},{'name':'Bite'}]}
        log=apply_mod(data,{'action':[{'mode':'removeArr','names':['Bite']},
            {'mode':'renameArr','renames':{'rename':'Claw','with':'Claw of Ice'}},
            {'mode':'appendArr','items':{'name':'Roar'}},
            {'mode':'replaceArr','replace':'Roar','items':{'name':'Blast'}}]})
        self.assertEqual([r['name'] for r in data['action']],['Claw of Ice','Blast'])
        self.assertEqual(len(log),4)
    def test_falha_se_modificador_nao_localizado(self):
        with self.assertRaisesRegex(ValueError,'ausente'):
            apply_mod({'trait':[{'name':'One'}]}, {'trait':{'mode':'replaceArr','replace':'Two','items':{'name':'Done'}}})
    def test_compone_subclasse_sem_cruzar_edicao(self):
        parent={'id':'1','category':'subclass','partition':'entidade_candidata',
            'data':{'name':'Alchemist','source':'TCE','className':'Artificer','classSource':'TCE',
                    'shortName':'Alchemist','features':['A']}}
        target={'id':'2','category':'subclass','partition':'entidade_candidata',
            'data':{'name':'Alchemist','source':'TCE','className':'Artificer','classSource':'EFA',
                    '_copy':{'name':'Alchemist','source':'TCE','className':'Artificer',
                    'classSource':'TCE','shortName':'Alchemist'},'extra':1}}
        index={('subclass','Alchemist','TCE'):[parent,target]}
        resolved,log,status=resolve_record(target,index)
        self.assertEqual(status,'composicao_sintatica')
        self.assertEqual(resolved['features'],['A'])
        self.assertEqual(resolved['classSource'],'EFA')
        self.assertEqual(resolved['extra'],1)
    def test_nao_escolhe_entre_bases_ambiguas(self):
        first={'id':'1','category':'item','partition':'entidade_candidata','data':{'name':'Sword','source':'TCE'}}
        second={'id':'2','category':'item','partition':'entidade_candidata','data':{'name':'Sword','source':'TCE'}}
        target={'id':'3','category':'item','data':{'name':'Else','source':'TCE','_copy':{'name':'Sword','source':'TCE'}}}
        result,_,status=resolve_record(target,{('item','Sword','TCE'):[first,second]})
        self.assertIsNone(result)
        self.assertEqual(status,'base_ambigua')
    def test_aplica_variantes_sem_modificar_base(self):
        data={'name':'Goblin','source':'TCE','action':[{'name':'Claw'}],
            '_versions':[{'name':'Goblin Variant','_mod':{'action':{'mode':'renameArr',
                   'renames':{'rename':'Claw','with':'Frozen Claw'}}}}]}
        record={'id':'r','data':data,'category':'monster'}
        v=list(variants_of(record,deepcopy(data)))
        self.assertEqual(v[0]['status'],'variante_materializada_sintaticamente')
        self.assertEqual(v[0]['regra']['action'][0]['name'],'Frozen Claw')
        self.assertEqual(data['action'][0]['name'],'Claw')
    def test_aplica_prepends_sem_excluir_base(self):
        a={'entries':['Base text']}
        apply_mod(a,{'entries':{'mode':'prependArr','items':'New text'}})
        self.assertEqual(a['entries'],['New text','Base text'])

    def test_copia_de_itemtype_pela_abreviacao_unica(self):
        base={'id':'s','category':'itemType','partition':'entidade_candidata',
              'data':{'name':'Vehicle Water','abbreviation':'SHP','source':'XPHB','entries':['Ship']}}
        target={'id':'a','category':'itemType','partition':'entidade_candidata',
                'data':{'name':'Vehicle Air','abbreviation':'AIR','source':'XPHB',
                        '_copy':{'abbreviation':'SHP','source':'XPHB'}}}
        index={('itemType','Vehicle Water','XPHB'):[base],
               ('itemType','Vehicle Air','XPHB'):[target]}
        output,_,status=resolve_record(target,index)
        self.assertEqual(status,'composicao_sintatica')
        self.assertEqual(output['abbreviation'],'AIR')
        self.assertEqual(output['entries'],['Ship'])
        impostor={'id':'b','category':'itemType','partition':'entidade_candidata',
                   'data':{'name':'Another Ship','abbreviation':'SHP','source':'XPHB'}}
        output,_,status=resolve_record(target,{**index,('itemType','Another Ship','XPHB'):[impostor]})
        self.assertIsNone(output)
        self.assertEqual(status,'base_ambigua')

if __name__=='__main__':unittest.main()