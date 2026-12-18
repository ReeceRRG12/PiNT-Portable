# PiNT Desktop 1.7.0

Use **About PiNT → Check for updates** to see the latest stable release and
download the right package for Windows x64, Apple Silicon or Intel Mac.
If you use PiNT on an isolated network, you can keep using it offline.

## What's new

- Read the release notes and see the installed and available versions before
  choosing whether to download.
- Optionally check GitHub in the background when PiNT starts. Enable this
  in **Settings** and select **Apply Settings**. It starts off for everyone.
- Choose a folder, follow download progress and cancel at any time. PiNT
  checks the file size and SHA-256 against GitHub's release metadata. An
  existing file with the same name is left untouched.

## Downloads

- Windows x64 uses `PiNT-1.7.0-windows-x64.exe`.
- Apple Silicon uses `PiNT-1.7.0-macos-arm64.zip`.
- Intel Mac uses `PiNT-1.7.0-macos-x64.zip`.
- `SHA256SUMS.txt` lists checksums for all three packages.

## Installing an update

If you're running 1.6.0 or earlier, install 1.7.0 manually once to get the
new controls. For future updates, PiNT downloads the package after you
confirm. Export any scan results you want to keep and quit when ready.

- On Windows, use the downloaded EXE in place of your previous copy.
- On Mac, extract the ZIP and replace your copy of PiNT.app.

Saved settings carry over. PiNT never launches the download or restarts for
you. Windows builds are unsigned. Mac builds are ad-hoc signed and have no
Apple Developer ID signature or notarisation. Your operating system may
display a warning or limit launch. Physical network capture and clean-system
capture setup remain unverified.
