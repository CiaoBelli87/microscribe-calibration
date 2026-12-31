# MicroScribe Calibration Lab — GitHub Windows build project

Source-based calibration prototype v0.3.3 (explicit Windows sidebar sizing), reorganised for automated Windows
EXE builds. Supports the legacy five-axis RS-232 MicroScribe DH0.5 protocol.
The arm, SPAT, cube and solver workspaces are preserved. The supplied STL
is bundled as-is. The approved dashboard image is a design reference;
the currently functional Tkinter interface uses simplified views.

## Download and run (no Python or compilation on the measuring PC)

After a successful GitHub Actions run, open its **Artifacts** section and
download the appropriate ZIP, extract it and double-click the EXE.

| Artifact | Target | Status |
|---|---|---|
| MicroScribe-standard-x64 | Windows 10/11 and Windows 8.1 x64 | Target, not yet tested on those operating systems |
| MicroScribe-legacy-x64 | Windows 7 SP1 x64 | Experimental; unsupported legacy runtime; must be tested on a real target or VM |

The legacy build uses Python 3.8.10 (end of life), NumPy 1.24.4, SciPy
1.10.1 and PyInstaller 5.13.2. PyInstaller 5.13.2 officially supports
Windows 8 and newer, so Windows 7 compatibility is not guaranteed.
Windows 7 may require current-for-that-OS servicing updates and the
Universal C Runtime. Do not weaken OS security settings. Use the legacy
build on an isolated measurement PC only. Windows XP, Vista and 32-bit
Windows are not supported by this project. Windows 8.0 is not a verified target.

The portable release is one EXE, with Tcl/Tk, Python, scientific libraries
and fixture assets bundled. A working RS-232 or USB-to-RS-232 adapter driver
must already be installed. EXE files are unsigned. No vendor SDK installer
or DLL is required by this serial implementation.

## Upload this repository to GitHub

1. Extract the project ZIP. Create an empty **private** GitHub repository
   (recommended because the fixture and recorded device data are yours).
   Do not add a README, license or .gitignore during repository creation.
2. Open Git Bash or a terminal inside the extracted project root.
   Confirm that you can see app.py and the hidden .github directory.
3. Run the following (replace the URL with your own):

   ```bash
   git init -b main
   git add .
   git commit -m "MicroScribe calibration lab: Windows builds"
   git remote add origin https://github.com/YOUR-ACCOUNT/microscribe-calibration.git
   git push -u origin main
   ```

   If Git asks for your author name/email, set them using git config.
4. On GitHub, choose **Actions > Build Windows EXE**. A push to main or master
   automatically starts compilation; you can also select **Run workflow**.
5. Open the completed run. Both build jobs run all source regression tests,
   package a single-file executable, launch the bundled EXE in self-test mode,
   and publish that profile's artifact only if these checks pass.
6. Download and extract the desired artifact. The ZIP contains its EXE,
   self-test.json and SHA256SUMS.txt.

To publish both EXEs permanently in GitHub Releases rather than retaining
the build artifacts for 30 days, push a version tag:

```bash
git tag v0.3.3
git push origin v0.3.3
```

The release job requires both builds to succeed and publishes the EXEs
and a combined checksum list. Repository policy must permit GitHub Actions
and workflow-token release creation. No PAT is needed by the workflow.

## Developer build (optional, on Windows)

From a terminal with 64-bit Python 3.12 installed:

```powershell
py -3.12 -m venv .venv-standard
.\.venv-standard\Scripts\python.exe -m pip install --only-binary=:all: -r requirements/standard.txt
.\.venv-standard\Scripts\python.exe scripts/build_windows.py --profile standard
```

For legacy, use Python 3.8 and .venv-legacy, requirements/legacy.txt and
--profile legacy. The standard artifact is produced under dist/standard;
the legacy EXE under dist/legacy. Run from source with the environment's
Python and app.py if needed. Internet is required to build, **not** to run
a successfully bundled EXE.

## Operating instructions

See [the operating guide](docs/OPERATING_GUIDE.md). Start with Synthetic
demo before connecting the physical arm. Calibration is host-side only.
The result is not a factory calibration or an accuracy certificate.
An independently checked artifact and physical validation are required.

## Validation and current limitations

The build runner is Windows Server 2022, not Windows 7, 8.1 or 10.
CI smoke tests check the frozen app on the runner, including its fixture
assets, import of serial support, navigation, synthetic data and solver.
They are not an operating system compatibility or serial-hardware test.
Before relying on an older OS, test startup, synthetic calibration, COM
enumeration, saved sessions, and live capture on that exact Windows version.
See docs/BUILD_VALIDATION.md for checks performed in the preparation environment.

No GitHub repository has been created or pushed to from this preparation
environment. No Windows executable is included in this source ZIP.
The first actual build occurs in your GitHub repository.
No open-source license has been assigned; confirm rights before making
the repository public. Do not redistribute the vendor SDK without permission.

## References

- Python Windows OS support: https://docs.python.org/3.12/using/windows.html
- PyInstaller 5.13.2 requirements: https://www.pyinstaller.org/en/v5.13.2/requirements.html
- PyInstaller 5.13.2 legacy platform note: https://pypi.org/project/pyinstaller/5.13.2/
- GitHub runner image: https://github.com/actions/runner-images/blob/main/images/windows/Windows2022-Readme.md
