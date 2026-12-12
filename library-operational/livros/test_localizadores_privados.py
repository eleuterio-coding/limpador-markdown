import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from auditar_localizadores_privados import auditar_um,auditar_seis,CODES

def fixture(path,code,items):
    with zipfile.ZipFile(path,"w") as z:
        rows=[{"category":"item","path":"data/items.json","pointer":f"/item/{i}",
               "id":f"data/items.json#/item/{i}","data":{"source":code,"name":"Teste",**kwargs}}
              for i,kwargs in enumerate(items)]
        z.writestr("entidades-candidatas.jsonl","\n".join(json.dumps(r) for r in rows))

class TestLocalizadores(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.paths={c:Path(temp.name)/(c+".zip") for c in CODES}
        for c,p in self.paths.items():fixture(p,c,[{"page":10},{}])
    def test_seis_fontes_com_e_sem_paginas_sem_homologar(self):
        r=auditar_seis(self.paths)
        self.assertEqual(r["entidades"],12)
        self.assertEqual(r["com_pagina"],6)
        self.assertEqual(r["sem_pagina"],6)
        self.assertFalse(r["fidelidade_validada_pdf"])
    def test_pagina_ausente_e_valida_nao_equivale_a_pdf(self):
        self.assertFalse(auditar_um("XPHB",self.paths["XPHB"])["homologado"])
    def test_pagina_ilegal_bloqueia(self):
        for v in (True,0,-5,"20",2.5):
            with self.subTest(page=v):
                fixture(self.paths["XPHB"],"XPHB",[{"page":v}])
                with self.assertRaisesRegex(ValueError,"pagina_malformada"):
                    auditar_um("XPHB",self.paths["XPHB"])
    def test_fonte_ou_localizador_divergente(self):
        with self.assertRaisesRegex(ValueError,"fonte_ou_identidade_invalida"):
            auditar_um("XGE",self.paths["XPHB"])
        with zipfile.ZipFile(self.paths["XGE"],"w") as z:
            r={"category":"item","path":"data/items.json","pointer":"/item/0",
               "id":"data/items.json#/item/0","data":{"source":"XGE","page":12}}
            z.writestr("entidades-candidatas.jsonl",json.dumps(r)+"\n"+json.dumps(r))
        with self.assertRaisesRegex(ValueError,"identidade_duplicada"):
            auditar_um("XGE",self.paths["XGE"])
    def test_pdf_interno_e_lote_incompleto_sao_recusados(self):
        with zipfile.ZipFile(self.paths["TCE"],"a") as z:z.writestr("documento.pdf",b"FIXTURE")
        with self.assertRaisesRegex(ValueError,"pdf_inesperado"):
            auditar_um("TCE",self.paths["TCE"])
        with self.assertRaisesRegex(ValueError,"seis_fontes_obrigatorias"):
            auditar_seis({"XPHB":self.paths["XPHB"]})
if __name__=="__main__":unittest.main()
