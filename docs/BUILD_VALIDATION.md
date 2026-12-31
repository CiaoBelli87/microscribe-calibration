# Build preparation validation

- Recovered the exact v0.3 source package and retained its core solver,
  demo, original fixture and original 14-test suite.
- Updated asset paths, added explicit UTF-8 trace loading and bundled-app
  self-test. Added standard/legacy dependencies and Windows CI workflow.
- 10 numerical and serial-replay tests passed locally on Linux (Python 3.12,
  NumPy 2.3.5, SciPy 1.17.0); see current_test_log.txt.
- All Python files parsed with Python 3.8 grammar; this is syntax checking,
  not a test of the pinned legacy runtime.
- YAML parsed successfully; build matrix and release dependency checked.
- The 4 GUI tests require a display and could not be rerun here. The
  prior v0.3 validation log records their previous pass. GitHub CI will
  rerun all 14 tests and the frozen EXE self-test for both profiles.
- No Windows build was executed here. GitHub execution, dependencies,
  the frozen EXE, old-OS compatibility and physical serial hardware
  remain pending.

## Sidebar layout fix (v0.3.2)

The user-supplied Windows runner log showed 13/14 passing source tests;
test_navigation_and_resize failed (canvas 536 px before and after toggle).
The build was correctly halted before packaging.

- Replaced mixed pack direction geometry in the outer workspace with a
  two-column grid and independent content container.
- Made the Arm drawing a weighted column with a non-propagating frame;
  readings remain a separate natural-width column.
- Sidebar stays 195 px expanded / 52 px collapsed, with the 8 px gap.
- The GUI test now waits for mapped widgets/layout events and asserts
  sidebar widths, content growth, at least 140 px of recovered canvas
  width and return to the exact initial widths. No skip or disabled test.
- All 10 numerical and serial-replay tests passed again locally.
- The preparation environment has no working graphical display, so
  this revised GUI test and the Windows executable build are pending
  GitHub Actions verification.

## v0.3.3 explicit layout

The user's standard and legacy Windows runner logs both confirmed 13/14
tests passing in v0.3.2. The reported collapsed layout remained:
window 1028, sidebar 195, content 809, canvas 385.

- Removed grid/requested-size negotiation from the workspace's two outer
  panels and use explicit Tk place allocation (195 or 52 pixels; 8px gap;
  content width = actual workspace width minus sidebar and gap).
- Changed GUI test to use the real toggle button and verify two successive
  collapse/expand cycles, exact allocated sidebar width and content bounds,
  plus at least 140 pixels of canvas gain corrected for window-width changes.
- Added a display-independent sizing-command regression test. Total: 15 tests.
- 11 headless tests passed locally (10 numerical/serial, 1 sizing contract).
  The four real GUI tests and frozen EXE checks must still run on Windows CI.
- No changes to kinematics, calibration solver, serial protocol or fixture.
