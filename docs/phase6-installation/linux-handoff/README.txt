FRELLED - offline Linux baseline probe
======================================

This first handoff only records the Linux/Blender environment. It does not
install FRELLED, packages or system software. Missing scientific packages are
expected in a fresh Blender and will be recorded rather than installed.

1. Copy FRELLED_Linux_Probe.txt into a separate folder on the Linux workstation,
   outside the Blender installation. For example, use ~/FRELLED-Linux-Tests/.
   It contains Python source despite its email-friendly .txt extension.

2. Open a terminal in that folder. If Blender is on PATH, run:

   python3 FRELLED_Linux_Probe.txt

   Otherwise, supply the full path to the Blender executable, for example:

   python3 FRELLED_Linux_Probe.txt "/home/YOUR_NAME/blender-5.2.1-linux-x64/blender"

   Replace that example with the actual installed Blender path. You can drag
   the Blender executable from the file manager into the terminal to insert
   its path. No chmod or sudo command is needed.

3. The probe prints the location of LINUX_BASELINE_REPORT.txt. Return that
   one file, even if the probe reports a failure. Pasting its contents is fine.

All generated files and isolated Blender configuration directories stay under
"Beta Release Testing" beside this probe. Normal Blender configuration is not
selected. The probe runs in the background and should finish within two minutes.
It uses no network and requests no package installation. The report contains
OS/library versions and executable/resource paths, but no science inputs.

This establishes a baseline only. Process containment, cancellation, native
windows and GPU functionality require later focused checks. Later handoffs can
use the same single-command and plain-text-report approach. Offline scientific
testing will also require transferring Linux wheels downloaded on the laptop.

Preparation check (16 November 2026): both Python payloads parsed, the delivery
file matched tools/linux_runtime_probe.py byte for byte, and background Blender
plus its bundled-Python child completed in the isolated Windows test install.
That checks the transfer harness only.

Native report received (16 November 2026): Mint 20.2 x86_64, glibc 2.31,
Blender 5.2.1, bundled Python 3.13.13, NumPy 2.3.4 and OpenImageIO 3.1.13.1.
Background Blender and its isolated child both returned zero. Other scientific
packages are absent as expected. No repeat of this baseline is needed.

The pinned PySide6 Essentials/shiboken 6.11.2 Linux wheels require glibc 2.34,
so this workstation needs a separate Qt compatibility decision before plotting
window validation. Standard-library process-lifecycle checks can proceed here.

The first returned report placed the test folder inside the Blender directory.
Its existing outputs are left alone. The probe now refuses that layout before
creating new files. Use the separate folder above for any future handoff.
