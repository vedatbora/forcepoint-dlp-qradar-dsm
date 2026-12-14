#!/usr/bin/env python3
"""Build a local QRadar CMT candidate. No network access or installation."""
import argparse
import base64
import copy
import csv
import time
import uuid
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    with (ROOT / path).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def read_export(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith('.xml')]
            if len(names) != 1:
                raise ValueError('Expected a CMT archive containing one XML file.')
            if archive.getinfo(names[0]).file_size > 50_000_000:
                raise ValueError('Export XML exceeds the 50 MB safety limit.')
            data = archive.read(names[0])
    else:
        if path.stat().st_size > 50_000_000:
            raise ValueError('Export XML exceeds the 50 MB safety limit.')
        data = path.read_bytes()
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():
        raise ValueError('DTD/entity declarations are not supported.')
    node = ET.fromstring(data)
    if node.tag != 'content':
        raise ValueError('Expected QRadar CMT content XML.')
    return node


def add(parent, tag, fields):
    node = ET.SubElement(parent, tag)
    for key, value in fields.items():
        ET.SubElement(node, key).text = str(value)
    return node


def build(args):
    export = read_export(args.target_export)
    devices = [d for d in export.findall('sensordevicetype')
               if d.findtext('devicetypename') == args.dsm_name]
    if len(devices) != 1:
        raise ValueError('Specify the exact internal name of one newly created custom DSM.')
    device = devices[0]
    target_id = device.findtext('id')
    target_uuid = uuid.UUID(device.findtext('uuid'))
    if not target_id.isdecimal() or int(target_id) < 4000 or device.findtext('devicetypeoverride') != '4000':
        raise ValueError('Expected a custom DSM derived from IBM Custom DSM (4000), not a vendor DSM.')
    if 'dlp' not in args.dsm_name.lower() or not args.dsm_name.lower().endswith('custom'):
        raise ValueError('Choose a dedicated DLP custom DSM, not an existing vendor DSM.')
    if device.findtext('extension_id') not in (None, '', '-1', '0'):
        raise ValueError('Target DSM already has an extension. Use a fresh, empty custom DSM.')
    if any(x.findtext('devicetypeid') == target_id for x in export.findall('dsmevent') + export.findall('ariel_property_expression')):
        raise ValueError('Target DSM already has mappings or property expressions in this export.')
    version = export.findtext('qradarversion')
    if not version:
        raise ValueError('No QRadar version found in target export.')
    # A local ID range must be explicitly selected by the administrator.
    # Export checks are not a substitute for a full target inventory.
    ranges = [range(args.record_base, args.record_base + 81), range(args.qid_base, args.qid_base + 40), range(args.property_sequence_base, args.property_sequence_base + 29)]
    if any(a.start < 1 or a.stop > 2147483648 for a in ranges):
        raise ValueError('All numeric ranges must be positive signed 32-bit integers.')
    if any(max(a.start, b.start) < min(a.stop, b.stop) for i,a in enumerate(ranges) for b in ranges[i+1:]):
        raise ValueError('Numeric ranges must not overlap.')
    if args.low_level_category < 1:
        raise ValueError('Specify a verified low-level category ID.')
    for x in export:
        for k, interval in [('id',ranges[0]), ('qid',ranges[1]), ('sequenceid',ranges[2])]:
            v = x.findtext(k, '')
            if v.isdecimal() and int(v) in interval:
                raise ValueError(f'ID range collision in target export: {k}={v}')
    # Only retain the fields needed by the original tested device record.
    required = ['uniqueperhost','devicetypecredibility','uuid','dsmparameter','devicecategoryid','defaultlanguageid','devicetypedescription','id','devicetypename','devicetypeoverride','mask']
    if any(device.find(k) is None for k in required):
        raise ValueError('Target DSM export structure differs from the supported schema.')
    out = ET.Element('content')
    ET.SubElement(out,'qradarversion').text = version
    def uid(kind, name):
        return str(uuid.uuid5(target_uuid, 'forcepoint-dlp-public/v1/' + kind + '/' + name))
    stamp = str(int(time.time() * 1000))
    sample = (ROOT/'samples/synthetic_events.txt').read_text(encoding='utf-8').splitlines()[0]
    payload = base64.b64encode(sample.encode()).decode()
    props = rows('properties/property_catalog.csv')
    mappings = rows('mappings/qid_mappings.csv')
    if len(props) != 29 or len(mappings) != 40:
        raise ValueError('Unexpected catalog size.')
    existing_names = {x.findtext('propertyname') for x in export.findall('ariel_regex_property')}
    existing_qnames = {x.findtext('qname') for x in export.findall('qidmap')}
    if existing_names.intersection(p['name'] for p in props) or existing_qnames.intersection(m['name'] for m in mappings):
        raise ValueError('Property or QID name collision in supplied export.')
    for i,p in enumerate(props):
        add(out,'ariel_regex_property',dict(tenant_id=0,creationdate=stamp,is_list_type='false',propertyname=p['name'],deprecated='false',forceparse='false',languagetag='en-US',propertytype=p['type'],description=p['description'],autodiscovered='false',sequenceid=args.property_sequence_base+i,database='events',datepattern='',id=uid('property',p['name']),editdate=stamp,username=args.owner))
    for p in props:
        add(out,'ariel_property_expression',dict(ap_id=uid('property',p['name']),creationdate=stamp,adaptive_enabled='false',deviceid=-1,qid=-1,sequenceid=2000,enabled='true',devicetypeid=target_id,parse_control=1,capturegroup=p['capture_group'],regex=p['regex'],payload=payload,propertybase='com.q1labs.core.types.event.NormalizedEventProperties$Payload',rank=-1,id=uid('expression',p['name']),category=-1,editdate=stamp,username=args.owner))
    lsx = (ROOT/'dsm/Forcepoint_DLP_LSX.xml.in').read_text(encoding='utf-8').replace('__DSM_ID__',target_id)
    ET.fromstring(lsx)
    add(out,'device_ext',dict(xml=base64.b64encode(lsx.encode()).decode(),use_condition=0,name=args.dsm_name+'_ext',description='Forcepoint DLP 10.4 CEF incident parsing',id=args.record_base,uuid=uid('extension',args.dsm_name),enabled='true'))
    d=ET.SubElement(out,'sensordevicetype')
    for k in required:
        d.append(copy.deepcopy(device.find(k)))
    ET.SubElement(d,'extension_id').text=str(args.record_base)
    for i,m in enumerate(mappings):
        add(out,'qidmap',dict(severity=m['severity'],lowlevelcategory=args.low_level_category,reverseip='false',qid=args.qid_base+i,uuid=uid('qid',m['name']),ratethreshold=0,rateinterval=0,qdescription=m['description'],catpipename='Foxtrot',ratelongwindow=0,qname=m['name'],rateshortwindow=0,id=args.record_base+1+i))
    for i,m in enumerate(mappings):
        add(out,'dsmevent',dict(credibility=0,customevent='true',deviceeventcategory=m['event_category'],id=args.record_base+41+i,unravelevent=0,uuid=uid('mapping',m['name']),qidmapid=args.record_base+1+i,deviceeventid=m['event_id'],devicetypeid=target_id))
    ET.indent(out)
    data=ET.tostring(out,encoding='utf-8',xml_declaration=True)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.output,'x',zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('Forcepoint_DLP_ContentExport.xml',data)
    print(f'Wrote local candidate: {args.output}')
    print('29 properties, 29 expressions, 40 QIDs, 40 mappings, 1 DSM, 1 LSX.')
    print('No changes made to QRadar. Validate ID ranges, name conflicts, and mapping in a lab before importing.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target-export',type=Path,required=True)
    parser.add_argument('--dsm-name',required=True,help='Exact internal name of a fresh DLP custom DSM')
    parser.add_argument('--record-base',type=int,required=True,help='Locally verified start of 81 free transport IDs')
    parser.add_argument('--qid-base',type=int,required=True,help='Locally verified start of 40 valid free QID numbers')
    parser.add_argument('--property-sequence-base',type=int,required=True,help='Locally verified start of 29 free property sequence IDs')
    parser.add_argument('--low-level-category',type=int,required=True,help='Locally verified category ID')
    parser.add_argument('--owner',required=True,help='Existing local QRadar user')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    try:
        build(args)
    except (ValueError, OSError, ET.ParseError, zipfile.BadZipFile) as exc:
        parser.exit(1,f'Error: {exc}\n')

if __name__=='__main__':
    main()
