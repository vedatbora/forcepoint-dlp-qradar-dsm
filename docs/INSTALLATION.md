# Installation (lab first)

## 1. Prepare the target

Use a supported QRadar lab deployment and retain a current configuration backup. This preview is based on the 7.6.0 FP1 CMT schema. Do not downgrade imports. Create an empty dedicated DSM in **Admin → DSM Editor → Create New**, e.g. `Forcepoint DLP Public`. Do not change an existing Forcepoint V Series/Web Proxy DSM. Leave all live source assignments untouched.

On the QRadar Console, use the supported Content Management Tool (CMT):

```sh
/opt/qradar/bin/contentManagement.pl -a search -c 24 -r '.*'
```

Identify the new custom DSM's internal name and numeric ID. Export only that log source type (replace `TARGET_DSM_ID` and choose your own local directory):

```sh
/opt/qradar/bin/contentManagement.pl -a export -c 24 -i TARGET_DSM_ID -o /path/to/local/export -t ZIP
```

Keep the export private. CMT can include dependencies, so do not publish it. Copy it to your local workstation. The builder accepts a CMT ZIP containing one XML file, or a CMT XML file.

## 2. Verify target identifiers

Inspect your target's existing extension IDs, custom QID numbers, transport record IDs, property sequence IDs, names and valid low-level categories using supported administration tools or IBM support. Reserve/check 81 candidate record IDs, 40 candidate QID numbers and 29 property sequence IDs, all non-overlapping. Choose a valid low-level category ID and existing QRadar owner. There are no recommended universal ranges; the builder deliberately does not guess these. Its collision checks are limited to records visible in the supplied export, not the full target system. If you cannot verify these ranges, use the catalog and LSX as manual DSM Editor reference instead. The generated CMT is not guaranteed to allocate/remap IDs safely.

## 3. Generate a local candidate

Run locally using Python 3.9+. Replace every uppercase placeholder below with your actual lab values (do not use placeholders as literal arguments).

```sh
python scripts/build_package.py \
  --target-export /path/to/target-export.zip \
  --dsm-name EXACT_INTERNAL_CUSTOM_DSM_NAME \
  --record-base FREE_RECORD_ID_START \
  --qid-base FREE_QID_START \
  --property-sequence-base FREE_PROPERTY_SEQUENCE_START \
  --low-level-category VERIFIED_CATEGORY_ID \
  --owner EXISTING_QRADAR_USERNAME \
  --output local/Forcepoint_DLP_CMT.zip
```

The builder writes a ZIP with the target custom DSM definition and its new LSX, properties, QID definitions and mappings. It refuses an already attached extension and visible collisions, but cannot check unseen content. UUIDs are derived locally from the target DSM UUID; the output is deployment-specific. Do not commit it or the target export. Do not rerun blindly against a previously populated DSM.

## 4. Lab import and preview

Copy only the generated ZIP to the lab Console. Review the XML first, and ensure backups and collision checks are complete. IBM CMT `update` can modify existing content with matching names, so use a fresh isolated lab DSM and verify all names. Never run simultaneous imports.

```sh
/opt/qradar/bin/contentManagement.pl -a update -f /path/to/Forcepoint_DLP_CMT.zip
```

Confirm 29 property definitions, 29 expressions, 40 QIDs, 40 mappings, one DSM and one extension are reported (140 content records). Zero skipped or failed is expected for a fresh target. Confirm actual allocated QIDs and cross-references in DSM Editor. An accepted import is not proof of correct parsing. Paste `samples/synthetic_events.txt` into the DSM Workspace and compare to the expected mappings. See [VALIDATION.md](VALIDATION.md).

## 5. Controlled deployment

Only after the lab passes, repeat the approved process with the intended environment's own export and identifiers. Select the DLP log source, not the Web Proxy source. Change only its Log Source Type to the verified custom DLP DSM, keeping the protocol, identifier and collector settings intact. Deploy changes. Confirm fresh events and verify Web Proxy is unaffected. Use the previous source type for immediate routing rollback if needed; removal/restoration of imported shared objects requires an approved QRadar configuration recovery plan. Existing stored QIDs will not automatically be rewritten.

## Official references

- [IBM QRadar 7.6: Exporting contents from the DSM Editor](https://www.ibm.com/docs/en/qsip/7.6.0?topic=qradar-exporting-contents-from-dsm-editor)
- [IBM QRadar 7.6: Updating content by using the content management script](https://www.ibm.com/docs/en/qsip/7.6.0?topic=content-updating-by-using-management-script)
- [IBM QRadar 7.6: Properties in the DSM Editor](https://www.ibm.com/docs/en/qsip/7.6.0?topic=qradar-properties-in-dsm-editor)
- [IBM QRadar 7.6: Custom log source types](https://www.ibm.com/docs/en/qsip/7.6.0?topic=qradar-custom-log-source-types)
