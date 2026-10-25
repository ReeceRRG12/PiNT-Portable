# PiNT Desktop 1.6.0

Stable release for Windows x64, macOS Apple Silicon and macOS Intel.

This release includes the 1.6 desktop refresh, native Mac packages, saved
preferences and the protocol, DHCP, adapter and export fixes from both betas.
The complete desktop source review also repaired:

- SNMP response matching and BER structure validation. Replies must match the
  selected host, request ID, version, community and requested OID. Incomplete
  walks now report errors while retaining partial results.
- mDNS queries on the selected adapter, socket cleanup and send-error reporting;
  service records across response sections and case-insensitive DNS identities.
- Adapter changes retaining the old ARP subnet or running monitor; stale monitor
  callbacks creating duplicate polling loops after Stop/Start.
- TCP socket failures appearing as closed ports and invalid timeout/port inputs.
- Spreadsheet formula interpretation in CSV exports and Unicode table sorting.

## Downloads

- `PiNT-1.6.0-windows-x64.exe`
- `PiNT-1.6.0-macos-arm64.zip`
- `PiNT-1.6.0-macos-x64.zip`
- `SHA256SUMS.txt`

No Python installation is required. Extract the Mac ZIP before launching PiNT.
Windows capture features require Npcap. macOS capture requires appropriate BPF
permissions. See the README for setup guidance; PiNT does not change privileges.

## Verification and platform limitations

86 offline tests cover synthetic packets, mocked network failures, GUI callbacks
and export round trips. Local macOS verification passed 85 tests with one
Windows-only check skipped, a native arm64 build and signature integrity check,
all ten GUI panels at two window sizes, and real loopback SNMP v1/v2c and TCP
integration. Windows and both Mac architecture CI builds are checked before
publication. The release assets are built from the tagged source commit.

**The Windows executable is unsigned. Both Mac packages use ad-hoc signatures;
they are not Apple Developer ID signed or notarised. Operating-system security
warnings or launch restrictions may apply.** Physical switch/network acceptance,
clean-system capture setup and Apple distribution signing remain outstanding.
Stable publication was explicitly approved with these limitations disclosed.
Passing the available checks does not establish zero bugs or universal hardware
interoperability.

The complete [review record](https://github.com/ReeceRRG12/PiNT-Portable/blob/v1.6.0/docs/stability-review-2026-10-25.md)
records the findings, checks and remaining work.
