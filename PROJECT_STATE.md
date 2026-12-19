# PiNT desktop refresh

## Desktop 1.7.1 release checkpoint, 19 December 2026

Reece requested publication of the reviewed artwork. [PiNT Desktop 1.7.1](https://github.com/ReeceRRG12/PiNT-Portable/releases/tag/v1.7.1)
went live as the latest stable release at 06:11:27 UTC (ID `488830465`).
The annotated tag `v1.7.1` and `stable` point to [fa16b09](https://github.com/ReeceRRG12/PiNT-Portable/commit/fa16b092ac7124914c2a2c25ee45d5bac88ed8b3).
Changes cover the application and About artwork, version metadata and
[release documentation](docs/release-notes-1.7.1.md).

- [Windows x64](https://github.com/ReeceRRG12/PiNT-Portable/actions/runs/50452546957) passed all 110 tests.
  Both [Mac builds](https://github.com/ReeceRRG12/PiNT-Portable/actions/runs/50452546941) passed 109 with one Windows-only skip.
- Verified all three Actions digests, 1.7.1 version resources, updater and
  certificate data. All ten embedded Windows icon frames matched the ICO.
  Both Mac apps contained the approved icon and About artwork, passed ZIP and
  strict signature checks, had 80 Mach-O files of the expected architecture
  and started on Apple Silicon, using Rosetta for Intel.
- Compared all draft and public files byte for byte with the verified packages
  and checksum list. The public updater selected each correct download from
  1.7.0 and offered no further update to 1.7.1.
- The Windows EXE was inspected without launching it. Windows is unsigned.
  Mac signing remains ad hoc. No changes to signing, notarisation or network
  capture testing.

Release complete. Start future work from current main, which includes this
checkpoint after the release commit.

## Release checkpoint, 18 December 2026

Reece authorised pushing 1.7.0 to GitHub and publishing it as the latest
stable release once the release checks passed. This superseded the earlier
local-only scope. The release is complete.

- [PiNT Desktop 1.7.0](https://github.com/ReeceRRG12/PiNT-Portable/releases/tag/v1.7.0)
  was published on 18 December 2026 at 13:00:12 UTC. GitHub's public latest
  release API returned ID `487898651` with draft and prerelease both false.
- The annotated tag `v1.7.0` and `stable` point to
  [08d48c8](https://github.com/ReeceRRG12/PiNT-Portable/commit/08d48c834dc456c63ce093367c14ca274b7c2b22).
  Both workflows passed on that commit. [Windows x64](https://github.com/ReeceRRG12/PiNT-Portable/actions/runs/50299954472)
  passed 110 tests. [Intel and Apple Silicon Macs](https://github.com/ReeceRRG12/PiNT-Portable/actions/runs/50299954549)
  each passed 109 with one Windows-only PowerShell test skipped. All jobs
  passed imports and packaging. Both Mac jobs passed signature checks.
- All three downloaded CI archives matched their Actions SHA-256 digests.
  The Windows EXE is x64 with fixed file and product versions 1.7.0.0,
  product string 1.7.0 and prerelease flag clear. Both Mac ZIPs passed
  integrity checks. Each extracted bundle reported 1.7.0, passed strict
  signature verification and contained 80 Mach-O files of the expected
  architecture. Each package contained the updater and TLS certificate data.
- The two Mac apps started without a launch exception on Apple Silicon,
  using Rosetta for Intel. The Windows EXE was inspected without launching
  it. Windows remains unsigned and Mac signing is ad-hoc. Apple Developer ID
  signing, notarisation and physical network capture acceptance remain open.
- The three versioned packages and [SHA256SUMS.txt](https://github.com/ReeceRRG12/PiNT-Portable/releases/download/v1.7.0/SHA256SUMS.txt)
  were downloaded from the draft and compared byte for byte before publication.
  After publication the unauthenticated updater detected no update at 1.7.0.
  Simulating an older installed version on the Mac, it selected and downloaded
  all three public packages. Every file and the public manifest matched the
  verified originals. These CI builds supersede the earlier local test build.

No release action remains. For future maintenance start from current main,
which includes this documentation-only checkpoint after the release tag.
Keep the versioned package naming and integrity data required by 1.7.0.

### Implementation brief

Prepare PiNT Desktop 1.7.0 in this worktree. Add a manual stable release check
in About, opt-in launch checks, release notes and confirmed downloads for the
three existing packages. Provide a reusable prompt for other apps. Success
means offline tests, responsive UI, the correct package and digest verified
before saving, and a local packaging check. Preserve settings and sessions.
Keep installation manual. No publishing, platform signing changes, scans or
changes to other apps. Start from verified main `d35b02e` on
`codex/desktop-1.7-updates`. The published 1.6.0 assets have SHA-256 digests
in the public release API.

### 1.7.0 implementation checkpoint, 18 December 2026

- Local implementation complete. About and Settings support update checks,
  with launch checks off by default. Select a local folder to confirm a
  download. Matching, verification, cancellation and installation guidance
  are in `updater.py` and `gui/updates.py`. See the [release notes](docs/release-notes-1.7.0.md)
  and [reusable prompt](docs/reusable-update-prompt.md).
- Local tests on macOS arm64 with Python 3.14.4 ran 110 cases. 109 passed and
  the Windows PowerShell parser test was skipped. Dependency checks and Python
  3.11 syntax checks passed. Real GUI smoke tested About and Settings at
  1240x820 and 1000x640, plus compact layouts. Simulated responses covered
  offline failure, offer, retry, successful download, cancellation and quit
  mid-transfer. Both cancellation paths left the temporary destination empty.
- The public API matched all three 1.6.0 packages. The updater rejected a
  downgrade and, simulating 1.5.0, fetched the published arm64 ZIP into a
  temporary directory. Its size, SHA-256 and quarantine attribute were checked.
  The downloaded package was discarded without execution.
- The local PyInstaller build is in `dist/PiNT-1.7.0-macos-arm64.zip` (ignored).
  ZIP integrity, extracted bundle version, certificate data and strict ad-hoc
  signature verification passed. The extracted app ran for eight seconds
  without a startup exception. Separate GUI checks used the source.
- No tag, push or publication. If release work is authorised, next run the
  Windows x64 and both macOS CI jobs on the final commit, verify downloads on
  the target platforms and use the exact versioned asset names in the README.
  Windows and Intel Mac builds were not run locally. Publisher signing and
  notarisation remain outstanding. Automatic installation stays out of scope.

## Previous task and checkpoint, 25 October 2026

Goal: review the complete desktop codebase, fix confirmed stability defects and
publish a stable release once the existing acceptance criteria are met.
Deliverables: a recorded review, meaningful offline regressions, verified builds
and the latest stable release. Preserve the current architecture and avoid
live network scans, host permission changes and unrelated website work.

Starting point: clean `codex/release-1.6-checkpoint` at `f832335`. The previous
checkpoint records 70 offline tests and three published Beta 2 packages. Hardware
acceptance and Developer ID signing/notarisation remain unverified. Reece has been
asked for any subsequent evidence while the source review continues. Reece
confirmed none had been completed, then explicitly directed that the new release
become the latest stable release after these limitations were explained. This
overrides the earlier requirement to retain prerelease status. Publish v1.6.0,
disclose the remaining hardware/signing limits and never imply those checks passed.

Stages: complete source and test review; reproduce and repair confirmed defects;
verify tests and builds; publish v1.6.0 as the latest stable release.
Work exceeding 30 minutes will continue in verified, resumable stages. Preserve
10% in each available usage window. Initial weekly allowance: 28% remaining.

### Verified source checkpoint

- Reviewed all source modules, tests, CI workflows and packaging definitions.
  Upstream main verified at `f8323358d5f16762558bb5f0636d6fde1d06034e`.
- Repaired nine finding groups, recorded in `docs/stability-review-2026-10-25.md`.
  Added 16 offline tests; 86 now run, with 85 passing and one Windows-only check
  skipped locally. The new regressions reproduce failures against the old source.
- Runtime imports, dependency consistency, Python 3.11 syntax parsing of 38 files
  and whitespace checks passed. Isolated environment:
  `/tmp/pint-review-20261025/bin/python` (Python 3.14.4).
- Local arm64 packaging and strict signature integrity verification passed.
  Real GUI smoke opened ten panels at 1240x820 and 1000x640, refreshed session
  results and exercised the adapter callback without callback exceptions.
- Real UDP loopback SNMP v1/v2c GET/WALK and TCP open/closed socket integration
  passed; no external hosts contacted. No external scans or host privilege changes.
- `security find-identity -v -p codesigning` reports zero valid identities.
  Windows remains unsigned; Mac bundles use ad-hoc signing without notarisation.
- Reece explicitly authorised pushing and making the release, and specified that
  it must become the latest stable release. Version metadata and release notes
  now target v1.6.0. The code is on `codex/stability-review-20261025`.

### Release checkpoint, v1.6.0 published

- [PiNT Desktop 1.6.0](https://github.com/ReeceRRG12/PiNT-Portable/releases/tag/v1.6.0)
  was published on 25 October 2026 at 12:14:59 UTC as the latest stable release.
  GitHub's latest-release endpoint confirms release ID `423380563`, draft false
  and prerelease false. Reece explicitly approved stable status after the
  outstanding physical acceptance and signing limitations were explained.
- Release source `9a30529c664b622cb8a6b794ee992b6440c65892` was pushed to main
  without force. Annotated tag `v1.6.0` resolves to that exact commit.
- Exact-commit CI passed:
  [Windows x64](https://github.com/ReeceRRG12/PiNT-Portable/actions/runs/40191764774)
  ran all 86 tests successfully;
  [macOS arm64/x64](https://github.com/ReeceRRG12/PiNT-Portable/actions/runs/40191764775)
  ran 86 tests per architecture, with 85 passing and the Windows-only check skipped.
  Runtime imports, packaging and both Mac signature integrity checks also passed.
- Downloaded Windows executable verified as x64, fixed/product version 1.6.0.0,
  product string 1.6.0, no prerelease flag and no embedded signature.
- Both Mac ZIPs passed archive integrity checks and were extracted with ditto.
  Info.plists report version/build 1.6.0 and the stable display string. All 80
  Mach-O files per package have the expected arm64 or x86_64 architecture; both
  extracted bundles passed `codesign --verify --deep --strict`.
- The actual downloaded arm64 package was launched and visually checked: adapter
  chooser and main window rendered successfully, showing v1.6.0. No scans started;
  the task-owned smoke test was quit afterwards.
- Published assets: `PiNT-1.6.0-windows-x64.exe`,
  `PiNT-1.6.0-macos-arm64.zip`, `PiNT-1.6.0-macos-x64.zip`, `SHA256SUMS.txt`.
  All four uploaded files were downloaded before publication and matched the
  verified local files byte for byte. Remote sizes and SHA-256 digests matched
  before and after publication. The manifest records the three package hashes.
- Local packages, logs and verification JSON are under
  `/tmp/pint-release-1.6.0-20261025`; durable downloads and build evidence are the
  release and CI links above. This checkpoint is documentation after the release
  tag and does not alter the binaries. The stable branch points at release source
  `9a30529`; main additionally records this publication checkpoint.

Current stage: review, confirmed repairs, verification and latest stable
publication complete. Remaining platform acceptance is disclosed in the release:
physical Windows/macOS interoperability, clean-system capture setup and Apple
Developer ID signing/notarisation. These were not performed or claimed complete.
No further release action is pending. Future maintenance should start from current
main, retain this exact release evidence and address those platform checks when
the necessary target systems and signing credentials are available.

## Current maintenance task — 10 October 2026

Requested outcome: pull the latest code, review it for bugs, and fix confirmed
defects. Fetched `origin`; `origin/main` and this clean worktree both started at
`45531cb`. Fast-forward integration reported already up to date.

Scope: bounded protocol, platform, GUI and export correctness review, with offline
regressions for confirmed defects. Retain the existing architecture and release
gates; no live network scans. On 10 October Reece authorized pushing these fixes
to main and publishing a new version. Release target: `v1.6.0-beta.2`, titled
PiNT Desktop 1.6 Beta 2, with Windows x64 and macOS arm64/x64 packages. Keep it
a prerelease until the existing hardware/signing gates are satisfied. Finish when the fixes pass
available tests and the remaining platform/hardware limits are recorded. Passing
checks provide evidence for this scope, not a guarantee that all bugs are absent.

## Checkpoint — maintenance review verified, 10 October 2026

- Source remains based on `45531cb3c7b9a8fe68197ed86e3c6136f1beb186`, matching
  freshly fetched `origin/main`. Changes are local and uncommitted on
  `codex/release-1.6-checkpoint`; nothing was pushed or published.
- Fixed SNMP OID decoding, truncated BER acceptance, and WALK subtree/progress
  checks; blank LLDP descriptions no longer abort discovery.
- DHCP capture starts before sending INFORM, matches transaction/client, and
  preserves multiple DNS/router addresses and classless routes.
- TCP hostname failures now report errors instead of zero open ports; sockets
  close on exceptions, controls recover, and results keep the scanned hostname.
- Monitor keeps the selected adapter instead of silently falling back to Wi-Fi;
  Change Adapter can return to Auto-detect. Unknown DHCP stays unknown in summaries.
- XLSX exports preserve discovered text as text (including leading `=` and Excel
  error-like strings) and remove XML-invalid control characters. mDNS CSV exports
  use UTF-8 and report file-write failures.
- Added 30 regression tests. Final command:
  `/tmp/pint-bugcheck-20261010/bin/python -m unittest discover -s tests -v`
  ran 70 tests: 69 passed, one Windows-only PowerShell parser check skipped on Mac.
  Protocol/export defects were reproduced against the original code before fixes.
- Runtime imports, byte compilation, Python 3.11 syntax compatibility, dependency
  consistency (`pip check`), and `git diff --check` passed. Tests ran in an isolated
  Python 3.14.4 environment installed from the existing requirements.
- Final suite uses mocked network I/O and explicit packet addresses. An earlier
  DHCP fixture attempted implicit ARP resolution and failed to open BPF in the
  sandbox; corrected before final verification, which emitted no capture warnings.
- No live-network acceptance, visual GUI validation, package rebuild, or Windows
  execution was performed in this task. Existing stable-release gates still apply.

## Release checkpoint — 1.6 Beta 2 published, 10 October 2026

- Reece explicitly authorized overriding the usage reserve to finish this release.
  The override applied to final verification/publication; normal reserve rules
  resume for subsequent work.
- Bugfix/version commit `c0711e02abf85131a2f21e4d1a7df69f00c33c43` was pushed
  to main without force and is the exact target of annotated tag `v1.6.0-beta.2`.
- [PiNT Desktop 1.6 Beta 2](https://github.com/ReeceRRG12/PiNT-Portable/releases/tag/v1.6.0-beta.2)
  was published on 10 October 2026 at 17:13 BST (16:13 UTC) as a prerelease.
  GitHub still identifies v1.5 as the latest stable release.
- Exact-commit CI passed:
  [Windows x64](https://github.com/ReeceRRG12/PiNT-Portable/actions/runs/38066471022),
  [macOS arm64/x64](https://github.com/ReeceRRG12/PiNT-Portable/actions/runs/38066470997).
  Workflows ran regression/import checks and packaged the app. Local suite:
  70 tests, 69 passed and one Windows-only check skipped on Mac.
- Windows executable verified: x64, fixed/product version 1.6.0.2,
  product string 1.6.0-beta.2 and prerelease flag. No embedded signature.
- Both Mac archives passed ZIP integrity checks and were extracted with ditto.
  Info.plists report version 1.6.0/build 1.6.2 and Beta 2. All 81 Mach-O files
  per package have the expected architecture (arm64 or x86_64). Both extracted
  apps passed `codesign --verify --deep --strict`. These remain ad-hoc signatures.
- Published assets: `PiNT-1.6-beta.2-windows-x64.exe`,
  `PiNT-1.6-beta.2-macos-arm64.zip`, `PiNT-1.6-beta.2-macos-x64.zip`, and
  `SHA256SUMS.txt`. All four remote upload sizes and SHA-256 digests matched the
  verified local files before and after publication; remote tag target verified.
- Local artifacts/manifests are in `/tmp/pint-release-beta2`; durable build evidence
  and downloads are the GitHub runs/release linked above. Committed release notes:
  `docs/release-notes-1.6-beta.2.md`.
- This final checkpoint is documentation after the release tag; it does not alter
  the released binaries. No live scans or physical-network acceptance were run.

Current stage: requested bugfix release complete. Next action before stable
promotion remains physical Windows/macOS network acceptance and Apple Developer
ID signing/notarization. Passing tests and builds do not guarantee zero bugs.

## Brief

Purpose: make PiNT a more reliable, readable desktop network utility on Windows
and macOS while retaining its Python, Scapy, and CustomTkinter foundation.

Scope (3 October 2026): implement the reviewed correctness fixes, refresh the GUI,
and add macOS platform support and packaging, based on upstream commit `a430f27`.
Release decision: preserve that previous `main` on `stable`, merge the refresh to
`main`, and publish version 1.6 Beta 1 with tag `v1.6.0-beta.1` and Windows x64,
macOS Apple Silicon, and macOS Intel downloads.

Deliverables and success criteria:
- Offline regressions cover CDP addresses, SNMP version/input handling, mDNS
  proxy addresses, and selection of the correct network adapter.
- Readable, consistent GUI with window sizing suitable for laptop displays.
- Platform-aware IP information, terminal launch, icons, and capture errors.
- Windows executable and macOS app build definitions, with truthful setup and
  verification documentation.
- A tagged GitHub prerelease whose three downloadable packages are built from
  the tagged main commit; v1.5 remains the latest stable release.

Non-goals: toolkit rewrite, new scanning protocols, unified scan history,
changing host capture privileges, or installing drivers.

Constraints: protect unrelated work; do not run active network scans during
development; no claims of Windows/hardware verification without that testing.
Apple distribution signing/notarization and target-hardware capture validation
are gates for a stable macOS release. The explicitly authorized beta may ship
before these gates with the limitations disclosed.

Stages: (1) protocol and platform correctness; (2) GUI integration;
(3) offline tests, local Mac GUI/build checks and documentation;
(4) preserve stable, merge versioned source, verify main CI, tag and publish beta.

Finish condition: scoped implementation passes available checks and the tagged
beta is published with all three verified packages and documented limitations.

## Checkpoint — 1.6 Beta 1 published

- Base: `a430f27`, matching `origin/main` when pulled. Review branch:
  `codex/desktop-refresh-macos`, merged pull request #3. Refresh commit: `6a5c154`.
- Previous main is preserved on `stable` at `a430f273a73c408325765502463e1d285d470da9`.
  Main received the refresh and version metadata in merge commit
  `71c8b34600af70e2cb382347293b4ed4cf235162`, tagged `v1.6.0-beta.1`.
- [PiNT Desktop 1.6 Beta 1](https://github.com/ReeceRRG12/PiNT-Portable/releases/tag/v1.6.0-beta.1)
  was published on 3 October 2026 as a prerelease. GitHub still reports v1.5 as
  the latest stable release.
- Final main CI passed: [Windows x64](https://github.com/ReeceRRG12/PiNT-Portable/actions/runs/37157663206)
  and [macOS Apple Silicon/Intel](https://github.com/ReeceRRG12/PiNT-Portable/actions/runs/37157663210).
  Each download was built from the tagged merge commit.
- Published assets: `PiNT-1.6-beta.1-windows-x64.exe`,
  `PiNT-1.6-beta.1-macos-arm64.zip`, `PiNT-1.6-beta.1-macos-x64.zip`, and
  `SHA256SUMS.txt`. All four upload sizes and SHA-256 digests matched locally
  verified files. Windows x64 architecture, 1.6.0.1 fixed version, 1.6.0-beta.1
  product version and prerelease flag were verified; it is unsigned.
- Both Mac archives were extracted and verified: expected arm64/x86_64
  architecture, version 1.6.0 / build 1.6.1, beta label, and valid ad-hoc signature.
- Plain text website update: [docs/website-update-1.6-beta.1.txt](docs/website-update-1.6-beta.1.txt).
- Fixed CDP address parsing, SNMP version and invalid OID handling, proxy mDNS
  addresses, missing psutil, and selected-adapter IP/DHCP consistency.
- Added native Windows CIM and macOS SystemConfiguration readers, friendly Mac
  interface names, native terminal launching, and explicit capture errors.
- Refreshed palette, typography, navigation, connection cards and sortable tables;
  fixed sizing/DPI behavior and persisted scan preferences. Windows capture setup
  now links to official Npcap downloads rather than running a pinned installer.
- Offline verification: `python -m unittest discover -s tests -v` ran 40 tests:
  39 passed; one Windows-only PowerShell parser test was skipped on macOS.
- Mac native IP reader verified outside the sandbox: selected interface/address
  matched, DHCP metadata available, DNS entries returned. No DHCP/network probes.
- All ten panels opened at 1240x820 without callback errors. Isolated layout checks
  at 1000x640 and 1100x700 found no clipped visible controls or callback errors;
  DPI bounds checked at 1x, 1.5x and 2x. Custom scan-option states still need manual
  acceptance testing with realistic long data.
- Built native Apple Silicon app using Python 3.14.4, CustomTkinter 6.0.0,
  Scapy 2.8.0, and PyInstaller 6.22.3. App and adapter chooser were visually
  verified after extracting the final ZIP. No scans were started.
- Earlier local validation artifact: `dist/PiNT-macos-arm64.zip` (about 22 MB).
  The published beta downloads above supersede this local build. Verified with
  `codesign --verify --deep --strict` after extraction. This is ad-hoc local
  signing, not Developer ID signing/notarization.
- Build staging outside the Documents directory avoided Finder metadata that
  caused signature verification of an unpacked copy there to fail. The ZIP
  preserves the verified app; generated bundles are excluded from source control.
- Desktop validation must target exact PiNT bundle paths and task-owned
  process/session IDs, leaving other Python applications untouched.
- `git diff --check` passed. Capture, socket and terminal-launch tests used mocks;
  no live scans, privilege changes or driver installations were performed.

## Next action — stable release acceptance

The requested beta publication is complete. The release/tag and Actions records
linked above are the publication and build evidence. The checkpoint and website
copy are documentation added after the release tag; they do not change the apps.

Before promoting macOS support to stable: validate LLDP/CDP, ARP, mDNS, DHCP,
SNMP v1/v2c and SSH on physical target hardware, confirm capture setup on clean
systems, and complete Apple Developer ID signing/notarization. The Windows beta
is unsigned; macOS beta bundles use ad-hoc signing.

Parked enhancements: system/light theme, unified history/export for all tools,
and scan cancellation. These are not part of this completed implementation.
