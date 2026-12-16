import json,tempfile,unittest,zipfile
from pathlib import Path
from hashlib import sha256
from executar_extensao_v6_privada import file_hash,pack,execute

class TestPipelineV6(unittest.TestCase):
    def test_sha_e_pacote_sem_erro(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);(base/'sub').mkdir()
            f=base/'sub/x.json';f.write_text('{}')
            self.assertEqual(file_hash(f),sha256(b'{}').hexdigest())
            pack(base/'valid.zip',base,[base/'sub'])
            with zipfile.ZipFile(base/'valid.zip') as z:
                self.assertEqual(z.testzip(),None)
                self.assertEqual(z.read('sub/x.json'),b'{}')
    def test_rejeita_fonte_ou_checkpoint_alterado(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            for d in ('v5','source','out'): (base/d).mkdir()
            with self.assertRaisesRegex((ValueError,FileNotFoundError),'Checkpoint|checkpoint'):
                execute(base/'v5',base/'source',base/'out')
            (base/'v5/checkpoint-privado.json').write_text(json.dumps({'format':'invalido'}))
            with self.assertRaisesRegex(ValueError,'invalido'):
                execute(base/'v5',base/'source',base/'out')

if __name__=='__main__':unittest.main()
