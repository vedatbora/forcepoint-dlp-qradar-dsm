import csv
import json
import re
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

class ParserTests(unittest.TestCase):
    def test_all_mapping_pairs(self):
        lsx = ET.parse(ROOT/'dsm/Forcepoint_DLP_LSX.xml.in').getroot()
        patterns = {p.get('id'): re.compile(p.text) for p in lsx.findall('pattern')}
        matchers = lsx.find('match-group').findall('matcher')
        def extract(field,payload):
            results=[]
            for m in matchers:
                if m.get('field') != field: continue
                found=patterns[m.get('pattern-id')].search(payload)
                if found:
                    fmt=m.get('capture-group')
                    results.append(found.group(int(fmt[1:])) if fmt.startswith('\\') else fmt)
            self.assertLessEqual(len(results),1)
            return results[0] if results else None
        with (ROOT/'mappings/qid_mappings.csv').open() as stream:
            pairs={(x['event_id'],x['event_category']) for x in csv.DictReader(stream)}
        with (ROOT/'properties/property_catalog.csv').open() as stream:
            props={x['name']:(re.compile(x['regex']),int(x['capture_group'])) for x in csv.DictReader(stream)}
        def prop(name,payload):
            rx,g=props['FP DLP '+name]; m=rx.search(payload)
            return m.group(g) if m else None
        seen=set()
        self.assertEqual(len(props),29)
        self.assertEqual(len(pairs),40)
        for case in json.loads((ROOT/'tests/cases.json').read_text()):
            with self.subTest(event=case['event_id'],channel=case['event_category'],special=case.get('special')):
                payload=case['payload']; pair=(extract('EventName',payload),extract('EventCategory',payload))
                self.assertEqual(pair,(case['event_id'],case['event_category'])); self.assertIn(pair,pairs); seen.add(pair)
                self.assertEqual(prop('Policy Name',payload),'Example Policy A; Example Policy B')
                self.assertEqual(prop('Destination Domain',payload),'example.org')
                if case.get('special')=='multi':
                    self.assertIsNone(prop('File Name',payload)); self.assertIsNone(prop('File Size Value',payload)); self.assertIn('second.pdf',prop('Attachments Raw',payload))
                else:
                    self.assertEqual(prop('File Name',payload),'example.txt'); self.assertEqual(prop('File Extension',payload),'txt'); self.assertEqual(prop('File Size Value',payload),'4,54'); self.assertEqual(prop('File Size Unit',payload),'MB')
                if case.get('special')=='missing':
                    self.assertIsNone(extract('UserName',payload)); self.assertIsNone(extract('SourceIp',payload))
                else:
                    self.assertEqual(extract('UserName',payload),'demo')
                    self.assertEqual(extract('SourceIp',payload),None if case.get('special')=='multi' else '192.0.2.10')
        self.assertEqual(seen,pairs)

if __name__=='__main__': unittest.main()
