"""Validações reproduzíveis e conservadoras sobre dados exclusivamente sintéticos."""
import json
import tempfile
import unittest
from pathlib import Path
from contratos_mecanicos_locais import inspect,run

class TestContratosMecanicos(unittest.TestCase):
    def test_formula_e_campo_local_nao_provam_homologacao(self):
        rule={'categoria':'spell','nome':'Exemplo','regra':{
          'level':3,'time':[{'number':1,'unit':'action'}],
          'duration':[{'type':'instant'}],'range':{'type':'point'},
          'entries':['If a target fails DC 15, it takes 2d6 damage.']}}
        r=inspect(rule)
        self.assertIn('nivel_magia_0_9',r['contratos_verificados'])
        self.assertEqual(r['dados']['ocorrencias_de_dados'],1)
        self.assertIn('condicao_ou_excecao_a_conferir',r['risco'])
        self.assertFalse(r['homologacao_semantica'])
    def test_nao_aceita_booleano_como_numero_ou_nivel_alto(self):
        rule={'categoria':'monster','nome':'Exemplo','regra':{
          'str':True,'dex':31,'con':16,'hp':{'average':-5}}}
        result=inspect(rule)
        self.assertEqual(set(result['anomalias']),{'atributo_invalido_str','atributo_invalido_dex','pv_invalido'})
        result=inspect({'categoria':'spell','nome':'Exemplo','regra':{'level':10}})
        self.assertIn('nivel_de_magia_ausente_ou_invalido',result['anomalias'])
    def test_todos_registros_inspecionados_em_pastas_separadas(self):
        with tempfile.TemporaryDirectory() as base:
            root=Path(base)
            for folder in ('out','revisar'):
                (root/folder).mkdir()
            sample={'categoria':'action','nome':'Example','regra':{'entries':['If you hit, roll 1d4.']}}
            (root/'out/XPHB.json').write_text(json.dumps([sample,sample]))
            (root/'revisar/XPHB-revisar.json').write_text(json.dumps([sample]))
            result=run(root/'out',root/'revisar',root/'private',codes=('XPHB',))
            c=result['XPHB']['totais']
            self.assertEqual((c['candidatos_inspecionados'],c['pendentes_inspecionados']),(2,1))
            with self.assertRaisesRegex(ValueError,'separado'):
                run(root/'out',root/'revisar',root/'out',codes=('XPHB',))

if __name__=='__main__':
    unittest.main()
