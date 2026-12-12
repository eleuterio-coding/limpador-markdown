"""Testes sintéticos RC4; nenhum conteúdo editorial ou caminho privado versionado."""
import copy
import hashlib
import json
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

from auditar_rc4_integridade_privada import auditar_rc4_lote_privado, CODES

def jbytes(x):
    return json.dumps(x,sort_keys=True,separators=(',',':')).encode('utf-8')

class TestRC4Conservador(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='rc4-fixture-')
        self.addCleanup(self.tmp.cleanup)
        self.paths={code:Path(self.tmp.name)/(code+'.zip') for code in CODES}
        self.report=self.create_batch()

    def makezip(self,code,**changes):
        path=self.paths[code]
        diag={'scope':{'publication':code},'planStatus':'bloqueado',
              'snapshotInput':'ausente','releaseIntegrity':'divergente',
              'bloquear_importacao':True,**changes}
        diagnostic=jbytes(diag)
        schema=b'{"type":"object","synthetic":true}'
        seal={'algorithm':'SHA-256','files':{
            'rc4/diagnostico.json':hashlib.sha256(diagnostic).hexdigest(),
            'schemas/2.0.0-rc.4/diagnostico.schema.json':hashlib.sha256(schema).hexdigest()}}
        with zipfile.ZipFile(path,'w') as z:
            z.writestr('rc4/diagnostico.json',diagnostic)
            z.writestr('rc4/selo.json',jbytes(seal))
            z.writestr('manifesto.json',jbytes({'rc4':diag}))
            z.writestr('schemas/2.0.0-rc.4/diagnostico.schema.json',schema)
        return path

    def create_batch(self):
        rows=[]
        for code in CODES:
            path=self.makezip(code)
            rows.append({'codigo':code,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                         'bytes':path.stat().st_size,'arquivos_zip':4,'digest_esperado_conferido':True,
                         'bloquear_importacao':True,'admitido':False,'homologado':False})
        return {'exit_code':0,'resultado':{'formato':'hub-resultado-triagem/1.0',
          'resultados':rows,'admitidos':0,'homologado':False,'bloquear_importacao':True}}

    def verify(self,report=None,paths=None):
        return auditar_rc4_lote_privado(paths or self.paths,report or self.report,
                                          diretorio_privado=self.tmp.name)

    def test_all_six_are_still_blocked(self):
        r=self.verify()
        self.assertEqual(r['fontes_examinadas'],6)
        self.assertEqual(r['arquivos_zip_verificados'],24)
        self.assertEqual(r['sha256_preflight_conferidos'],6)
        self.assertEqual(r['snapshots_ausentes'],6)
        self.assertFalse(r['habilita_importacao'])
        self.assertFalse(r['publicacao'])
        self.assertNotIn('rc4-fixture-',str(r))

    def test_modified_zip_bytes_are_rejected_even_when_zip_still_opens(self):
        with self.paths['XDMG'].open('ab') as f:
            f.write(b'extra_unsealed_bytes')
        with self.assertRaisesRegex(ValueError,'sha256_ou_tamanho_zip_divergente'):
            self.verify()

    def test_digest_and_expected_size_must_match(self):
        for key,new in [('sha256','0'*64),('bytes',1),('digest_esperado_conferido',False)]:
            with self.subTest(key=key):
                changed=copy.deepcopy(self.report)
                changed['resultado']['resultados'][0][key]=new
                with self.assertRaises(ValueError):self.verify(report=changed)

    def test_release_state_cannot_be_assumed_from_forged_preflight(self):
        for key,val in [('admitidos',1),('homologado',True),('bloquear_importacao',False)]:
            with self.subTest(key=key):
                changed=copy.deepcopy(self.report)
                changed['resultado'][key]=val
                with self.assertRaises(ValueError):self.verify(report=changed)

    def test_rc4_snapshot_or_integrity_rewrite_refused(self):
        for field,val in [('snapshotInput','presente'),('releaseIntegrity','valido'),
                          ('planStatus','aprovado'),('bloquear_importacao',False)]:
            with self.subTest(field=field):
                self.makezip('XGE',**{field:val})
                changed=copy.deepcopy(self.report)
                row=next(x for x in changed['resultado']['resultados'] if x['codigo']=='XGE')
                row['sha256']=hashlib.sha256(self.paths['XGE'].read_bytes()).hexdigest()
                row['bytes']=self.paths['XGE'].stat().st_size
                with self.assertRaisesRegex(ValueError,'rc4_diagnostico_ou_manifesto_invalido'):
                    self.verify(report=changed)

    def test_duplicate_or_missing_code_refused(self):
        with self.assertRaisesRegex(ValueError,'seis_codigos_obrigatorios'):
            self.verify(paths={'XPHB':self.paths['XPHB']})
        modified=copy.deepcopy(self.report)
        modified['resultado']['resultados'][0]['codigo']='XMM'
        with self.assertRaises(ValueError):self.verify(report=modified)

    def test_out_of_private_root_rejected(self):
        changed=dict(self.paths)
        changed['XMM']='/tmp/rc4-should-not-exist.zip'
        with self.assertRaises((ValueError,FileNotFoundError)):self.verify(paths=changed)
        changed=dict(self.paths)
        changed['XMM']=self.paths['XPHB']
        with self.assertRaisesRegex(ValueError,'zip_fora_da_area_privada_ou_duplicado'):
            self.verify(paths=changed)

    def test_preflight_valid_but_unsealed_member_fails(self):
        code='TCE'
        path=self.paths[code]
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',UserWarning)
            with zipfile.ZipFile(path,'a') as z:
                z.writestr('rc4/diagnostico.json',b'{}')
        changed=copy.deepcopy(self.report)
        row=next(x for x in changed['resultado']['resultados'] if x['codigo']==code)
        row['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        row['bytes']=path.stat().st_size
        row['arquivos_zip']=5
        with self.assertRaisesRegex(ValueError,'arquivo_zip_interno_invalido'):
            self.verify(report=changed)

if __name__=='__main__':
    unittest.main()
