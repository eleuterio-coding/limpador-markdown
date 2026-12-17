"""Testes sintéticos independentes da fonte para a auditoria incremental v8."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from auditar_formulas_privadas_v8 import compare, candidate_checks, formula_mean, audited_file, validate_v7


class FormulasV8(unittest.TestCase):
    def test_dice_mean(self):
        self.assertEqual(str(formula_mean("2d10 + 5")), "16")
        self.assertEqual(str(formula_mean("2d10 + 7")), "18")
        self.assertEqual(str(formula_mean("4d6 + 3")), "17")
        self.assertIsNone(formula_mean("2d(3+4)"))

    def test_inconsistent_hp_synthetic(self):
        self.assertEqual(compare(19, "2d8 + 2")["status"], "divergencia_aritmetica")
        self.assertEqual(compare(19, "2d8 + 10")["status"], "aritmeticamente_compativel")

    def test_inconsistent_damage_fixture(self):
        self.assertEqual(compare(31, "2d10 + 6")["status"], "divergencia_aritmetica")

    def test_trap_divergence(self):
        r = {"id": "trap", "partition": "entidade_candidata", "category": "trap",
             "data": {"name": "Trap", "entries": ["6 ({@damage 1d6 + 2}) plus 99 ({@damage 2d8 + 6})"]}}
        entries = list(candidate_checks("XDMG", r))
        self.assertEqual(len(entries), 2)
        self.assertEqual([x[3]["status"] for x in entries],
                         ["aritmeticamente_compativel", "divergencia_aritmetica"])

    def test_not_a_level_progression(self):
        r = {"id": "level", "partition": "entidade_candidata", "category": "monster",
             "data": {"name": "Entity", "action": [{"entries": ["At levels 5 ({@damage 2d6}), 11 ({@damage 3d6})"]}]}}
        self.assertEqual(list(candidate_checks("XPHB", r)), [])

    def test_ignore_non_candidates(self):
        r = {"id": "x", "partition": "contexto_nao_classificado", "category": "monster",
             "data": {"hp": {"average": 19, "formula": "3d8 + 4"}}}
        self.assertEqual(list(candidate_checks("MTF", r)), [])

    def test_archive_code_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "XMM.zip"
            with zipfile.ZipFile(zpath, "w") as z:
                z.writestr("manifesto.json", json.dumps({"code": "MTF"}))
                z.writestr("registros.jsonl", "")
            with self.assertRaisesRegex(ValueError, "Código"):
                audited_file(zpath, "XMM")

    def test_missing_v7_checkpoint_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                validate_v7(Path(tmp))


if __name__ == "__main__":
    unittest.main()