#!/bin/bash
# Headless underworlds demo: upstream Python unit tests (OpenGL visibility
# test under Xvfb), C++ libuwds load check, cascading-worlds example.
set -u
SRC=${UWDS_SRC:-/opt/underworlds}
OUT=${UWDS_OUT:-$(mktemp -d)}
status=0

echo "[demo] 1/3 upstream Python unit tests (all suites of testing/run_tests.py, under Xvfb)"
cd "$SRC/testing" || exit 1
xvfb-run -a -s "-screen 0 1024x768x24" python3 "$SRC/docker/run_suites.py" "$SRC/testing" > "$OUT/python_tests.log" 2>&1
rc=$?
grep -E '^\[suites\]|^\| ' "$OUT/python_tests.log"
if [ "$rc" -eq 0 ]; then echo "[demo] python tests: OK"; else echo "[demo] python tests: FAILED"; status=1; fi

echo "[demo] 2/3 C++ client library (libuwds.so) loads"
# CMakeLists.txt does not link libuwds against protobuf/gRPC++ (only the
# executables are), so those are loaded first with RTLD_GLOBAL.
if python3 -c "
import ctypes
for lib in ('libprotobuf.so.10', 'libgpr.so.3', 'libgrpc.so.3', 'libgrpc++.so.1', 'libuwds.so'):
    ctypes.CDLL(lib, mode=ctypes.RTLD_GLOBAL)
" > "$OUT/cpp_lib.log" 2>&1; then
    echo "[demo] libuwds.so: OK ($(nm -DC --defined-only /usr/local/lib/libuwds.so | grep -c 'uwds::') uwds:: symbols)"
else
    echo "[demo] libuwds.so: FAILED"; cat "$OUT/cpp_lib.log"; status=1
fi

echo "[demo] 3/3 cascading worlds + situation assessment"
cd "$SRC" || exit 1
python3 docker/cascade_demo.py testing/res > "$OUT/cascade.log" 2>&1 || status=1
grep '^\[cascade\]' "$OUT/cascade.log"

echo "[demo] logs in $OUT"
if [ "$status" -eq 0 ]; then echo "[demo] RESULT: PASS"; else echo "[demo] RESULT: FAIL"; fi
exit $status
