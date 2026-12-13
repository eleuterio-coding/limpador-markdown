"""Testes de ponte ZIP em fixtures isoladas, sem conteúdo editorial."""
import hashlib
import json
import unittest
import zipfile
import test_rc4_integridade_privada as base
from preparar_ponte_zip_consultiva_privada import preparar_fontes_zip,CODES

class TestPonteFonteZip(unittest.TestCase):
    def setUp(self):
        self.rc4=base.TestRC4Conservador('test_all_six_are_still_blocked')
        self.rc4.setUp()
        self.addCleanup(self.rc4.doCleanups)
        self.paths=self.rc4.paths
        self.report=self.rc4.report
        for code,path in self.paths.items():
            self.rc4.makezip(code,scope={'publication':code,'adapter':'dnd5e-5etools','system':'dnd5e',
               'edition':'5e-2024-revisada' if code in ('XPHB','XDMG','XMM') else 'nao_confirmada'})
            rows=[
              {'category':'item','partition':'entidade_candidata',
               'path':'data/items.json','pointer':f'/item/{idx}',
               'id':f'data/items.json#/item/{idx}',
               'data':{'source':code,'name':'FIXTURE_PRIVADA_NAO_EXPORTAR',**meta}}
              for idx,meta in enumerate([{'page':10},{}])
            ]
            with zipfile.ZipFile(path,'a') as z:
                z.writestr('entidades-candidatas.jsonl','\n'.join(json.dumps(x) for x in rows))
            pre=next(r for r in self.report['resultado']['resultados'] if r['codigo']==code)
            pre['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
            pre['bytes']=path.stat().st_size
            pre['arquivos_zip']=5
        self.root=self.rc4.tmp.name

    def scan(self):
        return preparar_fontes_zip(self.paths,self.report,diretorio_privado=self.root)

    def test_seis_zip_jsonl_nao_exigem_paginas_pdf_fabricadas(self):
        result=self.scan()
        self.assertEqual(result['total_fontes'],6)
        self.assertEqual(result['entidades_com_ancora'],12)
        self.assertEqual(result['paginas_nao_declaradas'],6)
        self.assertEqual(result['edicoes_nao_confirmadas'],3)
        self.assertEqual(result['snapshots_ausentes'],6)
        self.assertTrue(result['ponte_zip_jsonl_candidata'])
        self.assertFalse(result['schema_pdf_equivalente'])
        self.assertFalse(result['homologacao_documental'])
        self.assertFalse(result['importacao'])
        self.assertFalse(result['persistencia'])
        self.assertFalse(result['publicacao'])
        self.assertNotIn('FIXTURE_PRIVADA_NAO_EXPORTAR',str(result))

    def test_nenhum_item_vira_regra_execucao_ou_snapshot(self):
        r=self.scan()
        self.assertTrue(all(x['snapshot_rc4']=='ausente' and
                            x['mapeamento_nativo_2014_2024']=='nao_homologado' and
                            not x['execucao_regras'] for x in r['livros']))

    def test_historico_zip_adulterado_impede_consulta(self):
        with self.paths['XDMG'].open('ab') as p:p.write(b'mutacao_ficticia')
        with self.assertRaisesRegex(ValueError,'sha256_ou_tamanho_zip_divergente'):
            self.scan()

    def test_fonte_declarada_incorreta_bloqueia(self):
        path=self.paths['MTF']
        with zipfile.ZipFile(path,'a') as z:
            z.writestr('notas-sinteticas.txt',b'x')
        # Sem assinatura externa coerente, a ponte deve falhar antes de consultar o conteúdo
        with self.assertRaises(ValueError):self.scan()

    def test_lote_incompleto_e_caminho_privado_obrigatorios(self):
        with self.assertRaisesRegex(ValueError,'seis_codigos_obrigatorios'):
            preparar_fontes_zip({'XPHB':self.paths['XPHB']},self.report,diretorio_privado=self.root)

if __name__=='__main__':
    unittest.main()
