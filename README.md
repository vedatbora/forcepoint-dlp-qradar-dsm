# Forcepoint DLP DSM for IBM QRadar

Custom DSM for parsing and normalizing Forcepoint DLP 10.4 incident events in IBM QRadar SIEM. Uses the CEF syslog format and a dedicated custom log source type, independent of the Forcepoint Web Proxy DSM.

**Release:** `v1.0.0-public-preview`  
**Target:** IBM QRadar 7.6.0 FP1  
**Scope:** Forcepoint DLP Syslog incident events

## Features

- 29 custom event properties covering policies, users, file metadata, destinations, hosts, severity and incident metadata.
- 40 QID definitions and event mappings, covering four action groups and ten channel groups, including fallback classifications.
- Native Username and Source IP normalization (IPv4, where available).
- Action-based Event IDs and channel-based Event Categories instead of incident-specific QIDs.
- Multi-policy extraction from the CEF `cat` field, exposed as `FP DLP Policy Name`.
- Full attachment metadata, with separate filename, extension and reported size extraction for supported single-file events.
- Offline CMT package builder with deployment-specific identifiers.
- Synthetic test events and regression tests.

The `cat` field represents Forcepoint policy categories. Confirm how these correspond to policy names in your DLP configuration.

## Installation

1. Review the [installation guide](docs/INSTALLATION.md), [validation guide](docs/VALIDATION.md) and [security notes](SECURITY.md).
2. Create a dedicated custom DLP log source type in a lab QRadar deployment and export its definition locally.
3. Generate a CMT package using `scripts/build_package.py`, the local export and verified available ID ranges.
4. Import the generated package in the lab and validate parsing and event mappings in DSM Editor before assigning a live log source.

The builder runs offline and does not connect to QRadar. The repository archive is not a directly installable QRadar extension; CMT packages must be generated for the target deployment to avoid identifier and configuration conflicts. Keep local exports and generated deployment-specific packages out of the repository.

## Repository structure

| Path | Description |
| --- | --- |
| `dsm/Forcepoint_DLP_LSX.xml.in` | LSX template |
| `properties/property_catalog.csv` | Custom event property definitions |
| `mappings/qid_mappings.csv` | QID definitions and event mappings |
| `samples/synthetic_events.txt` | 42 synthetic test events |
| `scripts/build_package.py` | Offline CMT package builder |
| `tests/` | Regression tests |
| `docs/` | Installation and validation documentation |

## Running tests

Requires Python 3.9 or later. No external dependencies or network access are required.

Run from the repository root:

```bash
python -m unittest discover -s tests -v
```

## Compatibility and validation

| Component | Version / status |
| --- | --- |
| Forcepoint DLP | 10.4.0 |
| IBM QRadar | 7.6.0 FP1 (target) |
| Log format | CEF syslog |
| Original DSM integration | CMT import successful; HTTPS sample parsed and mapped in DSM Editor |
| Public package builder | Offline-tested; live import validation pending |

This release is a public preview. Back up the target configuration and validate the generated package in a lab before production deployment.

## Known limitations

- Parsing is based on the observed DLP Syslog CEF field order. Missing or reordered fields and other CEF formats may require additional expressions.
- Audit and system events, IPv6 normalization and native device-time conversion are not currently supported.
- Multi-file attachment values are preserved in their original form; individual file metadata is not extracted from arbitrary attachment lists.
- The optional `FP DLP AP Version` property has not been validated against real events.
- QID severity is a fixed classification. The original DLP severity is retained in a separate property.
- A `Permitted` action indicates the reported DLP policy outcome, not confirmed data exfiltration.
- Source IP handling should be verified for events reporting `N/A`.
- Not all custom properties are enabled for ingest-time indexing or rule evaluation by default.

## Security

All sample events are synthetic. No production logs, credentials or deployment-specific DSM identifiers are included. See [SECURITY.md](SECURITY.md).

## License and trademarks

No open-source license has been applied to this project.

IBM, QRadar and Forcepoint are trademarks of their respective owners. This is an independent integration and is not affiliated with or endorsed by IBM or Forcepoint. No vendor binaries or unmodified vendor export bundles are distributed.
