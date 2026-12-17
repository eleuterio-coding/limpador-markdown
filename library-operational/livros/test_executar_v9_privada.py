"""Testes sintéticos do módulo v9, sem dados de livros privados."""
import json
import tempfile
import unittest
from pathlib import Path
from hashlib import sha256

from executar_v9_privada import (
    audit_digest,prune_editions,parent_name_at,verified_equipment_mirror,
    scan_signals,save,read,digest,index_anchors,ability_in_node,lookup_legacy
)

class IncrementalV9(unittest.TestCase):
    def setUp(self):
        self.book={'bookData':[{'data':[{'name':'Tools','entries':[
            {'name':'Instrument (9 GP)','entries':[{'type':'list','items':[
                {'name':'Ability:','entry':'Strength'},
                {'name':'Weight:','entry':'8 lb.'}
            ]}]}]}]}]}
        self.p='data/book/book-xphb.json#/bookData/0/data/0/entries/0/entries/0/items/1/entry'
        self.a='data/book/book-xphb.json#/bookData/0/data/0/entries/0/entries/0/items/0/entry'
        self.item={'categoria':'baseitem','nome':'Instrument','regra':{
            'name':'Instrument','weight':8,
            'entries':[{'name':'Ability:','entries':['Strength']}]}}

    def test_prune_exact_version_field(self):
        changed=[]
        x={'categoria':'item','nome':'Thing','regra':{'edition':'one','abilities':[{'edition':'classic','value':1}]}}
        y=prune_editions(x,changed)
        self.assertEqual(y['regra'],{'abilities':[{'value':1}]})
        self.assertEqual(len(changed),2)
        self.assertEqual(x['regra']['edition'],'one')

    def test_prune_reject_unknown_edition(self):
        with self.assertRaises(ValueError):prune_editions({'edition':'edition-999'},[])

    def test_prune_reject_editorial_fields(self):
        with self.assertRaises(ValueError):prune_editions({'regra':{'page':99}},[])

    def test_pointer_resolves_owned_book_only(self):
        value,names=parent_name_at(self.book,self.p,'data/book/book-xphb.json')
        self.assertEqual(value,'8 lb.')
        self.assertIn('Instrument (9 GP)',names)
        with self.assertRaises(ValueError):parent_name_at(self.book,self.p,'data/book/book-xdmg.json')

    def test_weight_mirror_full_match(self):
        r={'categoria':'regra_de_capitulo','nome':'Weight:','regra':'8 lb.'}
        match=verified_equipment_mirror('XPHB',r,[self.p],self.book,[self.item])
        self.assertEqual(len(match),1)
        self.assertEqual(match[0]['entidade'],'Instrument')

    def test_weight_mirror_disagrees(self):
        r={'categoria':'regra_de_capitulo','nome':'Weight:','regra':'9 lb.'}
        self.assertIsNone(verified_equipment_mirror('XPHB',r,[self.p],self.book,[self.item]))

    def test_mirror_preserves_missing_canonical_item(self):
        r={'categoria':'regra_de_capitulo','nome':'Weight:','regra':'8 lb.'}
        self.assertIsNone(verified_equipment_mirror('XPHB',r,[self.p],self.book,[]))

    def test_mirror_rejects_ambiguous_target(self):
        r={'categoria':'regra_de_capitulo','nome':'Weight:','regra':'8 lb.'}
        self.assertIsNone(verified_equipment_mirror('XPHB',r,[self.p],self.book,[self.item,self.item]))

    def test_ability_mirror_full_match(self):
        r={'categoria':'regra_de_capitulo','nome':'Ability:','regra':'Strength'}
        self.assertTrue(ability_in_node(self.item['regra'],'Strength'))
        self.assertEqual(len(verified_equipment_mirror('XPHB',r,[self.a],self.book,[self.item])),1)

    def test_ability_mirror_disagrees(self):
        r={'categoria':'regra_de_capitulo','nome':'Ability:','regra':'Dexterity'}
        self.assertIsNone(verified_equipment_mirror('XPHB',r,[self.a],self.book,[self.item]))

    def test_not_mirror_other_edition(self):
        r={'categoria':'regra_de_capitulo','nome':'Weight:','regra':'8 lb.'}
        self.assertIsNone(verified_equipment_mirror('TCE',r,[self.p],self.book,[self.item]))

    def test_absent_anchor_not_closed(self):
        r={'categoria':'regra_de_capitulo','nome':'Weight:','regra':'8 lb.'}
        self.assertIsNone(verified_equipment_mirror('XPHB',r,[],self.book,[self.item]))

    def test_signals_are_indicative_only(self):
        row={'regra':'When a creature rolls 1d8, choose a condition.'}
        self.assertIn('condicao',scan_signals(row))
        self.assertIn('dado_aleatorio',scan_signals(row))

    def test_independent_digest_from_signature(self):
        r={'categoria':'test','nome':'Record','regra':'Test'}
        self.assertEqual(audit_digest(r),sha256(json.dumps(r,ensure_ascii=False,sort_keys=True).encode()).hexdigest())

    def test_read_write_reproducible(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.json';save(p,{'data':[1,2]})
            self.assertEqual(read(p),{'data':[1,2]})
            self.assertEqual(digest(p),sha256(p.read_bytes()).hexdigest())

if __name__=='__main__':unittest.main()