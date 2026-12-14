# Validation

## Evidence

- Earlier site-specific package: 140 content records accepted by CMT with zero skipped or failed on QRadar 7.6.0 FP1; one Endpoint HTTPS / Permitted sample was confirmed Parsed and Mapped in DSM Editor.
- Public edition: Python offline tests exercise all 40 mapping pairs plus two additional synthetic cases (multi-file and missing username/IP). A synthetic target export tests bundle structure, linkage and rejection of existing extensions and output overwrite. No real events are included.
- The public builder has not been tested with the live QRadar import engine. XML structure and Python regex tests do not establish Java/QRadar runtime behavior or production safety.

## DSM Preview checklist

- All 40 action/channel pairs (including fallback groups) map to the expected QID names in `mappings/qid_mappings.csv`.
- Native username and IPv4 source IP match the supplied values when present. Missing IP must not be interpreted as a real endpoint address.
- `FP DLP Policy Name` preserves both `Example Policy A; Example Policy B` entries.
- For one file, `example.txt`, `txt`, `4,54`, and `MB` appear in their corresponding properties.
- For multiple attachments, `Attachments Raw` preserves the complete string; single-file properties remain unset.
- Original severity and incident IDs are independent of QID severity and the normalized Event ID.
- Verify timestamp timezone separately; no native Device Time override is configured.
- Test actual local samples privately, including unusual field order, escaped characters and non-ASCII filenames.

## Live checks after deployment

Replace `TARGET_LOGSOURCE_ID` with the actual numerical source ID:

```sql
SELECT QIDNAME(qid) AS "Event Name", qid, COUNT(*) AS "Events"
FROM events
WHERE logsourceid = TARGET_LOGSOURCE_ID
GROUP BY qid
ORDER BY "Events" DESC
LAST 15 MINUTES
```

```sql
SELECT QIDNAME(qid) AS "Event Name", username,
       "FP DLP Policy Name", "FP DLP File Name",
       "FP DLP Action", "FP DLP Severity Type"
FROM events
WHERE logsourceid = TARGET_LOGSOURCE_ID
LAST 15 MINUTES
```

Use events received after the change. Verify unexpected Unknown/Stored events, compare raw payloads locally, and confirm the Web Proxy source still works. Enable only the required custom properties for rule processing/indexing after measuring performance; the candidate leaves `forceparse=false`.
