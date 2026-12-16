"""Regressão contra falsas exclusões de regras em partições auxiliares."""
import unittest
from extrair_exaustivo_privado import classify_record

class TestExclusoesConservadoras(unittest.TestCase):
    def test_copia_monstro_sem_descartar_corpo_mecanico(self):
        record={'partition':'complemento','category':'monsterFluff',
            'data':{'name':'Fixture','source':'XMM','_copy':{'name':'Base',
                '_mod':{'entries':{'mode':'setProp','value':['You can roll 1d4.']}}}}}
        self.assertEqual(classify_record(record)[0],'revisar')

    def test_item_com_template_mecanico_revisar(self):
        record={'partition':'contexto_nao_classificado','category':'itemEntry',
            'data':{'name':'Fixture','entriesTemplate':['You can gain {{item.bonus}}.']}}
        self.assertEqual(classify_record(record)[0],'revisar')

    def test_adaptadores_derivados_nao_viram_oraculos(self):
        record={'partition':'adaptador_foundry','category':'monsterFluff',
            'data':{'name':'Fixture','_copy':{'name':'Base'}}}
        self.assertEqual(classify_record(record)[0],'excluido')

    def test_carta_com_efeito_e_admitida_apenas_como_candidata(self):
        record={'partition':'contexto_nao_classificado','category':'card',
            'data':{'name':'Fixture','entries':['You can roll 1d4.']}}
        self.assertEqual(classify_record(record)[0],'candidata')

if __name__=='__main__':unittest.main()
