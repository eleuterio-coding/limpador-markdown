import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile

from reconciliar_lote_privado import (run, exact_index, source_confirmed, validate_choices,
                                      write, hash_file, signature)


class TesteReconciliacaoConservadora(unittest.TestCase):
    def test_igualdade_textual_integral_e_nao_parcial(self):
        c=[{'categoria':'item','nome':'alpha','regra':{'entries':['An explicit rule of sufficient length.']}}]
        idx=exact_index(c)
        self.assertEqual(len(idx['An explicit rule of sufficient length.']),1)
        self.assertNotIn('An explicit rule',idx)

    def test_texto_curto_nao_gera_vinculo(self):
        idx=exact_index([{'categoria':'item','nome':'alpha','regra':{'entries':['A short text']}}])
        self.assertEqual(dict(idx),{})

    def test_nao_usa_nome_como_prova(self):
        idx=exact_index([{'categoria':'item','nome':'A long name that is not the body','regra':{'entries':['real body']}}])
        self.assertEqual(dict(idx),{})

    def test_escolha_ausente_e_rejeitada(self):
        with self.assertRaises(ValueError):
            validate_choices([{'livro':'XPHB','sha256_registro':'wrong','tratamento':'promover_candidato',
                               'justificativa':'identificacao explicita','escopo':'item'}],{'XPHB':set()})

    def test_escolha_duplicada_e_rejeitada(self):
        choice={'livro':'XPHB','sha256_registro':'h','tratamento':'promover_candidato',
                'justificativa':'identificacao explicita','escopo':'item'}
        with self.assertRaises(ValueError):validate_choices([choice,choice],{'XPHB':{'h'}})

    def test_regra_original_mudada_bloqueia(self):
        row={'categoria':'regra_de_capitulo','nome':'fixture','regra':'An explicit mechanic.'}
        audit={'localizadores':['data/book/book-xphb.json#/entries/0']}
        with self.assertRaises(ValueError):source_confirmed(row,audit,{'entries':['different']},{},'XPHB')

    def test_sem_localizador_bloqueia(self):
        with self.assertRaises(ValueError):source_confirmed({'regra':'x'},{'localizadores':[]},{},{},'XPHB')

    def make_fixture(self,root):
        root=Path(root);src=root/'src';base=root/'base';src.mkdir();(base/'json-consultivos').mkdir(parents=True)
        (base/'auditoria-privada').mkdir()
        candidate={'categoria':'item','nome':'fixture','regra':{'entries':['A documented effect already in candidate.']}}
        duplicate={'categoria':'regra_de_capitulo','nome':'fixture','regra':'A documented effect already in candidate.'}
        fresh={'categoria':'regra_de_capitulo','nome':'fixture','regra':'A different original procedure with a measurable cost.'}
        zip_path=src/'XPHB-private.zip'
        book={'entries':[duplicate['regra'],fresh['regra']]}
        with zipfile.ZipFile(zip_path,'w') as z:
            z.writestr('manifesto.json',json.dumps({'code':'XPHB','bloquear_importacao':True}))
            z.writestr('registros.jsonl',json.dumps({'partition':'livro_composto','data':book})+'\n')
        write(base/'json-consultivos/XPHB.json',[candidate])
        write(base/'auditoria-privada/XPHB-pendentes.json',[duplicate,fresh])
        write(base/'auditoria-privada/XPHB-decisoes-por-registro.json',[
            {'sha256_registro':signature(row),'status':'revisao_pendente',
             'localizadores':[f'data/book/book-xphb.json#/entries/{i}']}
            for i,row in enumerate([duplicate,fresh])])
        ck={'formato':'hub-rpg-regras-entrega/9.0','commit_verificado':'fixture',
            'fontes_privadas_sha256':{'XPHB':hash_file(zip_path)},
            'biblioteca_jsons_sha256':{'XPHB':hash_file(base/'json-consultivos/XPHB.json')},
            'por_livro':{'XPHB':{'pendentes_v9':2}}}
        checkpoint=root/'ck.json';write(checkpoint,ck)
        decision=root/'decision.json';write(decision,[{'livro':'XPHB',
                     'sha256_registro':signature(fresh),'tratamento':'promover_candidato',
                     'justificativa':'procedimento mecanico e especifico','escopo':'fixture'}])
        return base,checkpoint,src,decision

    def test_resultado_conserva_promocao_e_vinculo(self):
        with TemporaryDirectory() as d:
            args=self.make_fixture(d)
            result=run(*args,Path(d)/'out',codes=('XPHB',))
            self.assertEqual(result['totais'],{'promovidos':1,'vinculados':1,
                                               'pendentes_atuais':0,'candidatos_atuais':2})
            self.assertFalse(result['gates']['homologacao_semantica_integral'])
            self.assertFalse(result['gates']['importacao_hub'])

    def test_hash_fonte_divergente_bloqueia(self):
        with TemporaryDirectory() as d:
            base,ck,src,decision=self.make_fixture(d)
            data=json.loads(ck.read_text());data['fontes_privadas_sha256']['XPHB']='0'*64;write(ck,data)
            with self.assertRaises(ValueError):run(base,ck,src,decision,Path(d)/'out',codes=('XPHB',))

    def test_hash_json_divergente_bloqueia(self):
        with TemporaryDirectory() as d:
            base,ck,src,decision=self.make_fixture(d)
            data=json.loads(ck.read_text());data['biblioteca_jsons_sha256']['XPHB']='0'*64;write(ck,data)
            with self.assertRaises(ValueError):run(base,ck,src,decision,Path(d)/'out',codes=('XPHB',))

    def test_rascunho_nao_sobrescreve_saida(self):
        with TemporaryDirectory() as d:
            base,ck,src,decision=self.make_fixture(d);(Path(d)/'out').mkdir()
            (Path(d)/'out'/'historico.json').write_text('{}')
            with self.assertRaises(ValueError):run(base,ck,src,decision,Path(d)/'out',codes=('XPHB',))


if __name__=='__main__':unittest.main()