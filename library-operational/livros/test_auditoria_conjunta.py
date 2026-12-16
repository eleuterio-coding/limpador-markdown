"""Testes sintéticos: auditoria individual e fechamento sem corpo."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from extrair_exaustivo_privado import process
from auditar_todos_candidatos_privados import audit_book
from fechar_pendencias_sem_corpo import split

class TestAuditoriaConjunta(unittest.TestCase):
    def test_verifica_fidelidade_e_detecta_alteracao(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'XDMG-fixture.zip'
            rows=[
              {'id':'data/book-xdmg.json#','path':'data/book-xdmg.json',
               'partition':'livro_composto','category':'book-xdmg',
               'data':{'bookData':[{'data':[{'type':'entries','name':'Round',
                    'entries':['You can attack once per round.']}]}]}},
              {'id':'data/items.json#/item/0','path':'data/items.json',
               'partition':'entidade_candidata','category':'item',
               'data':{'source':'XDMG','name':'Fixture','page':70,
                        'entries':['{@h} {@hit 4} to hit. Deal 1d8 damage.']}}]
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('manifesto.json',json.dumps({'code':'XDMG','bloquear_importacao':True}))
                z.writestr('rc4/diagnostico.json',json.dumps({'scope':{'publication':'XDMG'}}))
                z.writestr('registros.jsonl','\n'.join(json.dumps(x) for x in rows))
            process({'XDMG':p},root/'out',root/'review')
            report=audit_book('XDMG',p,root/'out',root/'review')
            self.assertEqual(report['falhas_estruturais'],0)
            self.assertTrue(report['auditoria_de_representacao'])
            self.assertFalse(report['homologacao_semantica'])
            path=root/'out/XDMG.json'
            data=json.loads(path.read_text())
            data[-1]['nome']='adulterado'
            path.write_text(json.dumps(data))
            report=audit_book('XDMG',p,root/'out',root/'review')
            self.assertGreater(report['falhas_estruturais'],0)

    def test_nao_descarta_tabela_nem_procedimento(self):
        source=[{'categoria':'itemFluff','regra':{'name':'Uninformative'}},
                {'categoria':'tabela_de_capitulo','regra':{'rows':[['1','Result']]}},
                {'categoria':'regra_de_capitulo','regra':'Pick one option.'}]
        rest,closed=split(source)
        self.assertEqual(len(rest),2)
        self.assertEqual(len(closed),1)
        self.assertEqual(len(rest)+len(closed),len(source))

if __name__=='__main__':unittest.main()
