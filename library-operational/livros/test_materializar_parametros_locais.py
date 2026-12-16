import unittest
from materializar_parametros_locais import fill

class FillTest(unittest.TestCase):
    def test_substitui_somente_parametro_local(self):
        it={'categoria':'magicvariant','regra':{'bonusWeapon':'+2','entries':
            ['You gain a {=bonusWeapon} bonus; not {=unknown}.','{{item.detail1}} remains unresolved.']}}
        got,receipt=fill(it)
        self.assertEqual(got['regra']['entries'][0],'You gain a +2 bonus; not {=unknown}.')
        self.assertIn('{{item.detail1}}',got['regra']['entries'][1])
        self.assertEqual(len(receipt),1)
        self.assertIn('{=bonusWeapon}',it['regra']['entries'][0])
    def test_nao_interpreta_parametro_nao_local(self):
        it={'regra':{'a':{'b':'{=x}'},'x':{'bad':1}}}
        self.assertEqual(fill(it)[1],[])

if __name__=='__main__':unittest.main()