import unittest
from verificar_tabelas_formulas_privadas import avg_dice,table_audit,simple_tests

class FormulaTest(unittest.TestCase):
    def test_pv_medio_arredonda_para_baixo(self):
        self.assertEqual(avg_dice('3d10 + 3'),19)
        self.assertEqual(avg_dice('4d8 - 2'),16)
        self.assertIsNone(avg_dice('foo()'))
    def test_detecta_intervalo_completo_lacuna_e_repeticao(self):
        complete={'colLabels':['d6','Result'],'rows':[['1-2','A'],['3-6','B']]}
        self.assertEqual(table_audit(complete)['classe'],'cobertura_completa')
        incomplete={'colLabels':['d6','Result'],'rows':[['1-3','A'],['3-5','B']]}
        r=table_audit(incomplete)
        self.assertEqual(r['quantidade_lacunas'],1)
        self.assertEqual(r['quantidade_sobreposicoes'],1)
    def test_zero_zero_no_percentil_equivale_a_cem(self):
        self.assertEqual(table_audit({'colLabels':['d100','Reward'],
            'rows':[['01–95','One'],['96–00','Two']]})['classe'],'cobertura_completa')
    def test_celula_com_rolagem_explicita(self):
        source={'colLabels':['d6','Effect'],'rows':[
            [{'type':'cell','roll':{'min':1,'max':3}},'A'],
            [{'type':'cell','roll':{'exact':4}},'B'],
            ['5-6','C']]}
        result=table_audit(source)
        self.assertEqual(result['classe'],'cobertura_completa')
        self.assertEqual(result['rolagens_com_resultado_unico_testadas'],6)
    def test_monstro_pv_esperado(self):
        rec={'categoria':'monster','regra':{'hp':{'average':19,'formula':'3d10 + 3'},'str':14}}
        ok,errors,lim=simple_tests(rec)
        self.assertFalse(errors)
        self.assertIn('pv_medio_consistente_com_formula',ok)

if __name__=='__main__':unittest.main()