"""Auditoria independente em material sintetico, sem livros no GitHub."""
import json
import unittest
from extrair_regras_cruas_privadas import run
from auditar_cobertura_capitulos import auditoria
from test_extrair_regras_cruas_privadas import TestRegrasCruas

class TestAuditoriaCapitulos(unittest.TestCase):
    def setUp(self):
        self.sample=TestRegrasCruas('test_seis_livros_sem_metadados_e_sem_lore')
        self.sample.setUp()
        self.addCleanup(self.sample.doCleanups)
        self.out=self.sample.root/'saida'
        self.review=self.sample.root/'revisao'
        run(self.sample.sources,self.out,self.review)
    def test_representa_todos_paragrafos_do_livro(self):
        result=auditoria(self.sample.sources,self.out,self.review)
        self.assertEqual(len(result),6)
        for item in result.values():
            self.assertGreater(item['folhas_textuais_de_capitulo'],0)
            self.assertEqual(item['nao_representadas'],0)
            self.assertFalse(item['integralmente_homologado'])
    def test_detecta_perda_real_de_fragmento(self):
        path=self.review/'TCE-revisar.json'
        data=json.loads(path.read_text())
        data=[x for x in data if 'Story only' not in str(x)]
        path.write_text(json.dumps(data))
        self.assertGreater(auditoria(self.sample.sources,self.out,self.review)['TCE']['nao_representadas'],0)

if __name__=='__main__':unittest.main()
