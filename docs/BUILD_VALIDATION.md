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
