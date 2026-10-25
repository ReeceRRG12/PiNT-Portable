# Desktop stability review, 25 October 2026

## Release decision

Reece explicitly directed that this release become the latest stable release,
after the outstanding physical acceptance and Apple signing requirements were
explained. This supersedes the earlier requirement to retain prerelease status.
Reece confirmed that no subsequent physical acceptance testing or Apple
signing/notarisation had been completed. This Mac
reports **zero valid code signing identities**. The notarisation tool is installed,
but that does not provide a Developer ID certificate or Apple account authority.
Publish v1.6.0 as stable with these limitations disclosed; do not describe the
unperformed acceptance work as completed.

## Scope and findings

Reviewed all application, network and GUI Python modules, session/export/settings
code, existing regression tests, both packaging specifications, version metadata
and both CI workflows. Upstream main was verified at
`f8323358d5f16762558bb5f0636d6fde1d06034e`, matching the review's starting point.
GitHub reported no open issues. No architecture changes or new scanning features.

Confirmed defects repaired:

| Priority | Trigger and previous behaviour | Repair |
| --- | --- | --- |
| P1 | An unrelated UDP reply could supply an SNMP result without matching the host, request ID, community, version or OID. Invalid PDU tags/trailing data were accepted. | Validate the response structure and identity, use random request IDs, and ignore unrelated replies within the original timeout. |
| P1 | A discovered device name beginning with a spreadsheet formula marker was written directly to CSV. | Escape dangerous text in both CSV export paths. XLSX retains its existing literal cell typing. |
| P2 | An SNMP WALK timeout or backwards OID appeared to complete successfully; errors after partial rows were hidden. | Report incomplete walks, retain partial rows with an explicit warning, and handle the SNMPv1 end of MIB convention. |
| P2 | mDNS queries used the default route while capture used the chosen adapter. Send failures were printed and sockets could leak. | Bind queries to that adapter's IPv4 address and multicast interface; bound socket waits, close sockets on failure, stop/join the query worker and report send errors. |
| P2 | Valid mDNS PTR records outside the answer section or with differently cased DNS names were missed or duplicated. | Read all record sections, ignore questions and normalise DNS identity and service types. |
| P2 | Changing adapters retained the previously detected ARP subnet and a monitor for the previous adapter. | Refresh automatically detected subnets, preserve manually entered subnets and stop monitoring on adapter changes. |
| P2 | A queued monitor callback after Stop/Start could create another polling loop. | Tag samples by monitor generation and ignore stale callbacks. |
| P2 | TCP socket/resource failures and invalid timeouts could report zero open ports. | Surface unexpected socket failures and reject invalid timeout values; recover the existing scan controls. Validate SNMP port/timeout inputs too. |
| P2 | Sorting a numeric Unicode name such as `²` could raise ValueError. | Convert only decimal digit fragments to integers. |

SNMP processing was checked against
[RFC 3416](https://www.rfc-editor.org/rfc/rfc3416), and mDNS record handling against
[RFC 6762](https://www.rfc-editor.org/rfc/rfc6762). These are protocol references,
not evidence of successful physical-device interoperability.

## Verification

- Baseline: 70 tests, 69 passed and one Windows-only PowerShell parser check skipped.
- Updated suite: 86 tests, 85 passed and the same Windows-only check skipped.
  Added 16 regressions. Replaying them against the original source reproduced the
  failures, including expected missing-method/signature errors for new adapter and
  monitor lifecycle behaviour.
- Runtime imports, dependency consistency, Python 3.11 syntax compatibility across
  38 Python files and whitespace checks passed.
- Local macOS arm64 PyInstaller build completed and passed
  `codesign --verify --deep --strict`. It remains ad-hoc signed, with unchanged
  Beta 2 metadata; it is a verification build, not a newly published release.
- Real GUI smoke test opened all ten panels at 1240x820 and 1000x640, refreshed
  session results and exercised the adapter callback without callback exceptions.
  This is a functional smoke test, not a full visual layout or hardware test.
- Real loopback UDP integration passed SNMP v1/v2c GET/WALK and TCP open/closed
  socket checks using temporary servers on 127.0.0.1; no external hosts contacted.
- Windows and macOS arm64/x64 CI results will be recorded in PROJECT_STATE.md.

Local temporary evidence: `/tmp/pint-review-tests.log`,
`/tmp/pint-review-original-results.log`, `/tmp/pint-review-build-20261025.log` and
`/tmp/pint-review-build-20261025/dist/PiNT.app`. Temporary files are not durable
release evidence; the committed review and CI records are the lasting records.

## Remaining acceptance and limits

Validate LLDP/CDP against actual switch advertisements, ARP discovery, mDNS
including a proxy/gateway, DHCP INFORM replies, SNMP v1/v2c and SSH on physical
Windows and macOS installations. Check capture setup and failure guidance on clean
systems. Developer ID signing, Apple notarisation and clean Mac launch
verification remain future platform acceptance work following the explicitly
approved stable publication.

OS hostname/reverse-DNS resolution can outlast scan packet timeouts. Existing scan
cancellation and unified history enhancements remain parked in PROJECT_STATE.md.
No external network scan, driver installation or capture-permission change was
performed. Passing these checks is evidence for this reviewed scope and cannot
establish that every possible bug or hardware incompatibility is absent.
