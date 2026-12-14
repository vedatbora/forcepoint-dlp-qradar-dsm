import base64
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

class BuilderTests(unittest.TestCase):
    def test_build_and_references(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp=Path(directory); target=tmp/'target.xml'; output=tmp/'candidate.zip'
            target.write_text('''<content><qradarversion>example-test-version</qradarversion><sensordevicetype><uniqueperhost>false</uniqueperhost><devicetypecredibility>5</devicetypecredibility><uuid>00000000-0000-4000-8000-000000000001</uuid><dsmparameter/><devicecategoryid>5</devicecategoryid><defaultlanguageid>1</defaultlanguageid><devicetypedescription>Example Forcepoint DLP</devicetypedescription><id>4999</id><devicetypename>ExampleDLPCustom</devicetypename><devicetypeoverride>4000</devicetypeoverride><mask>0</mask></sensordevicetype></content>''')
            command=[sys.executable,str(ROOT/'scripts/build_package.py'),'--target-export',str(target),'--dsm-name','ExampleDLPCustom','--record-base','1800000000','--qid-base','9000000','--property-sequence-base','90000','--low-level-category','9020','--owner','example','--output',str(output)]
            subprocess.run(command,check=True,capture_output=True)
            with zipfile.ZipFile(output) as z:
                self.assertIsNone(z.testzip()); node=ET.fromstring(z.read(z.namelist()[0]))
            counts={'ariel_regex_property':29,'ariel_property_expression':29,'qidmap':40,'dsmevent':40,'sensordevicetype':1,'device_ext':1,'qradarversion':1}
            self.assertEqual(set(x.tag for x in node),set(counts))
            for k,n in counts.items(): self.assertEqual(len(node.findall(k)),n)
            properties={x.findtext('id') for x in node.findall('ariel_regex_property')}; qids={x.findtext('id') for x in node.findall('qidmap')}
            for x in node.findall('ariel_property_expression'):
                self.assertIn(x.findtext('ap_id'),properties); self.assertEqual(x.findtext('devicetypeid'),'4999')
                self.assertIn('example.org',base64.b64decode(x.findtext('payload')).decode())
            for x in node.findall('dsmevent'):
                self.assertIn(x.findtext('qidmapid'),qids); self.assertEqual(x.findtext('devicetypeid'),'4999')
            self.assertEqual(node.findtext('sensordevicetype/extension_id'),node.findtext('device_ext/id'))
            lsx=ET.fromstring(base64.b64decode(node.findtext('device_ext/xml')))
            self.assertEqual(lsx.find('match-group').get('device-type-id-override'),'4999')
            # Never silently overwrite a package.
            self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)
            # Refuse an existing extension.
            target.write_text(target.read_text().replace('</sensordevicetype>','<extension_id>123</extension_id></sensordevicetype>'))
            output.unlink()
            self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)
            self.assertFalse(output.exists())

if __name__=='__main__': unittest.main()
