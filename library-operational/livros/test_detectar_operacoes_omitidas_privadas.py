import json,tempfile,unittest
from pathlib import Path
from detectar_operacoes_omitidas_privadas import extract,run

class TestOperacoesOmitidas(unittest.TestCase):
    def test_evidencias_de_tempo_e_escala(self):
        obj={'categoria':'regra_de_capitulo','nome':'Fuse','regra':'It takes 1 minute to rig the device.'}
        self.assertEqual(extract(obj)[0]['tipo'],'tempo_necessario_para_acionar')
        self.assertEqual(extract({'categoria':'regra_de_capitulo','nome':'Lore','regra':'The story can take place during a war.'}),[])
        self.assertTrue(extract({'categoria':'regra_de_capitulo','nome':'Map','regra':'Each hex on the map is equivalent to 30 miles.'}))
        self.assertTrue(extract({'categoria':'regra_de_capitulo','nome':'Holy Symbol','regra':'An emblem needs to be held or worn.'}))
    def test_contabilidade_e_auditoria(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for folder in ('base','pend'): (root/folder).mkdir()
            a={'categoria':'regra_de_capitulo','nome':'Fuse','regra':'It takes 2 minutes to prepare.'}
            b={'categoria':'regra_de_capitulo','nome':'Story','regra':'A mysterious device was found.'}
            (root/'base/XPHB.json').write_text('[]')
            (root/'pend/XPHB-a-revisar.json').write_text(json.dumps([a,b]))
            result=run(root/'base',root/'pend',root/'out',root/'audit',codes=('XPHB',))
            self.assertEqual(result['XPHB']['recuperados'],1)
            self.assertEqual(json.loads((root/'out/XPHB.json').read_text()),[a])
            self.assertEqual(json.loads((root/'audit/XPHB-pendentes.json').read_text()),[b])

if __name__=='__main__':unittest.main()
