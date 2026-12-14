# Forcepoint DLP DSM for IBM QRadar

Community-maintained CEF incident parsing and event normalization for Forcepoint DLP 10.4. Designed for a dedicated custom log source type in IBM QRadar SIEM.

**Release 1.0.0-public-preview** | **Target:** QRadar 7.6.0 FP1 | **Scope:** DLP Syslog incident events

> Independent integration, not an official IBM or Forcepoint product. The earlier site-specific CMT package was accepted by QRadar 7.6.0 FP1, and a sample HTTPS event was confirmed Parsed and Mapped in DSM Editor. This public package builder is a separate, offline-tested adaptation; it has not been imported into a live QRadar deployment. Do not install in production without a lab test and backup.

## Features

- 29 custom event properties (policy list, user/account/domain, attachments, filename, extension, displayed size, destination, host, severity and incident metadata).
- 40 QID definitions and Event ID / Event Category mappings: four action groups × ten channel groups, including fallback groups.
- Normalized Username and valid IPv4 Source IP, where present.
- Event ID uses the action; Event Category uses the normalized channel, avoiding a separate QID for each incident ID.
- The `cat` field is retained as `FP DLP Policy Name` (vendor policy categories; verify the interpretation in your DLP console). Multiple values remain intact.
- Full raw attachment values are retained; single-file size and extension are extracted only where supported.
- No production data, source instances, credentials, fixed deployment-specific DSM ID or UUID, or Web Proxy configuration in this repository.

## Start here

1. Review [installation](docs/INSTALLATION.md), [validation](docs/VALIDATION.md), and [security notes](SECURITY.md).
2. Create a fresh dedicated custom DLP DSM in a lab and export its definition locally. Do not upload that export to this repository.
3. Use the offline Python builder to generate a **local CMT candidate** with your own identifiers and verified free ID ranges. The builder does not connect to QRadar or modify a live system.
4. Test the candidate and all synthetic examples before assigning a live source.

There is intentionally no universal ready-to-import CMT ZIP: numeric IDs, UUIDs, low-level categories and existing names must be checked against the target deployment. The GitHub source ZIP is not itself an extension.

## Repository layout

| Path | Purpose |
|---|---|
| `dsm/Forcepoint_DLP_LSX.xml.in` | LSX template with target DSM placeholder |
| `properties/property_catalog.csv` | 29 extraction definitions |
| `mappings/qid_mappings.csv` | 40 QID and event mappings |
| `samples/synthetic_events.txt` | 42 invented sample events |
| `scripts/build_package.py` | Offline local CMT candidate generator |
| `tests/` | Offline regression tests |
| `docs/` | Installation and validation notes |

## Quick offline test

Requires Python 3.9+; no third-party packages or network access.

```sh
python -m unittest discover -s tests -v
```

## Limits

The parser assumes the observed DLP Syslog CEF field order. It is not a general-purpose CEF decoder. Missing/reordered keys or alternative event formats may not parse. Audit/system events, IPv6 normalization, native device-time conversion and arbitrary file list splitting are outside scope. `AP Version` is optional and has no real-event validation. QID severity is a suggested fixed mapping, not the original DLP severity. `Permitted` does not prove data exfiltration. Verify source IP handling when the input is `N/A`. Custom properties are not all enabled for ingest-time indexing or rules by default.

## License and trademarks

No license has been granted by this archive. The repository owner must confirm rights to publish and choose a license before public release; an optional MIT license template is provided in `docs/LICENSE-MIT.template`. IBM, QRadar and Forcepoint names are used for compatibility identification only. No vendor binaries or unmodified vendor export bundle are distributed.
