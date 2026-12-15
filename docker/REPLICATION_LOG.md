---
venue: IROS
year: 2018
repo: underworlds-robot__underworlds
url: https://github.com/underworlds-robot/underworlds
commit: 6ca657b
paper: "UNDERWORLDS: Cascading Situation Assessment for Robots"
languages: Python, C++
ros: none
upstream_docker: none
replication_files: Dockerfile, docker/run_demo.sh, docker/run_suites.py, docker/cascade_demo.py
base_image: ubuntu:18.04
gpu_required: "no"
data: bundled (testing/res .blend/.dae scenes)
demo: "all 11 upstream Python test suites (29 tests, OpenGL visibility test under Xvfb), libuwds.so load check, and a cascading-worlds example (spatial.blend -> filtered world -> spatial relations published as timeline situations, read back by another client)"
run_command: docker build -t osrr/underworlds-robot__underworlds:demo . && docker run --rm --cpus=3 -e NVIDIA_VISIBLE_DEVICES=void --name osrr_underworlds osrr/underworlds-robot__underworlds:demo
result: partial
result_detail: "upstream unit tests 28/29 pass (incl. spatial relations and OpenGL visibility); test_facing_property fails deterministically (test/data mismatch); timing races need suite re-runs in about 1 of 6 runs; cascade example: 6 relations (isontop, isin, isbelow) published and read back; C++ client and gtest suite do not compile upstream, only libuwds.so builds; 4/4 demo runs PASS"
fixes: Ubuntu 18.04 + Python 3.6 with grpcio 1.4.0 (as upstream CI, gRPC beta API) and protobuf 3.5.2; pygame 1.9.6 from pip (not packaged in 18.04); assimp + pyassimp built from the assimp master commit of 2018-06-29 (18.04's assimp 4.1 duplicates/loses Blender child objects, assimp 5.0.1 breaks material/camera handling); libopencv-dev for OpenCV CMake config; build only the libuwds target (C++ client/tests do not compile); preload protobuf/gRPC++ to load libuwds.so (not linked to them); suite runner re-runs racy suites up to twice
image_size: 1.46 GB
build_minutes: 12
work_minutes: 95
date: "2026-12-15"
---

## Summary

underworlds (S. Lemaignan, Y. Sallami, C. Wallbridge, A. Clodic, T. Belpaeme, R. Alami, IROS 2018) is a
distributed gRPC framework where clients share named *worlds* (scene graph + timeline) and build cascading
representations: one client reads a world and writes another. The Python server, client library and tools were
containerised on Ubuntu 18.04 / Python 3.6 with the gRPC version pinned by upstream CI. All 11 upstream Python
test suites run headless (OpenGL visibility under Xvfb). 28 of 29 tests pass. The one failure,
`test_facing_property`, is deterministic and comes from a mismatch between the test and the bundled .blend data.
A cascading example (loader -> filter client -> situation-assessment client -> reader) works. The C++ client
library compiles, but its example client and gtest suite do not compile upstream. The result is `partial`
because of the C++ part, the failing upstream test, and test races in the server.

**Paper identification.** The prompt's Paper field was "-". The repo README is titled "Underworlds: Geometric &
Temporal Representation for Robots" and `setup.py` names Séverin Lemaignan as author. In
the OSRR list of IROS 2018 papers with code (`IROS_2018_code_available.csv`, from an IEEE Xplore export), the entry "UNDERWORLDS: Cascading Situation Assessment for Robots"
(S. Lemaignan; Y. Sallami; C. Wallbridge; A. Clodic; T. Belpaeme; R. Alami), DOI 10.1109/IROS.2018.8594094,
`code_status=available`, has an abstract that matches the repo exactly ("lightweight framework for cascading
spatio-temporal situation assessment ... scene graphs ... timelines ... open-source tool"). The first author and
the third author (C. Wallbridge, the upstream committer `cwallbridge`) match the repo. No PDF of it was
available to us, so the repo URL could not be confirmed from the paper text.

## Repository

- Python package `src/underworlds` (server, client `Context`/worlds/scene/timeline proxies, ASSIMP model loader,
  spatial relations, OpenGL visibility monitor), CLI tools in `bin/`, C++ client library `src/libuwds`
  (CMake), Python unit tests `testing/*.py` with test scenes `testing/res/*.blend`, C++ gtest `testing/cpp`.
- Upstream CI: Travis, Ubuntu trusty, Python 3.6, `grpcio==1.4.0` (later versions have bugs, see
  `.travis.yml`), assimp built from master, `run_tests.py --nogl`.
- No Dockerfile, no ROS dependency in the core (an optional `uwds-tf` ROS bridge exists). The repo is a single
  commit (2020-10-13) of version 0.3.0.

## Steps

All builds and runs used `--cpus=3`, `make -j3` and `-e NVIDIA_VISIBLE_DEVICES=void` (CPU only; GPU containers
currently fail on the host and are not needed here). No ROS, so ROS_DOMAIN_ID 2 was not used.

1. Dockerfile on `ubuntu:18.04` (Python 3.6 as upstream CI). `python3-pygame` does not exist in 18.04:
   `E: Package 'python3-pygame' has no installation candidate`. Fixed with `pip install pygame==1.9.6`.
2. pip `grpcio==1.4.0` (cp36 manylinux wheel still on PyPI) and `protobuf==3.5.2`; `pip install .` of underworlds.
3. C++: `find_package(OpenCV)` failed with `libopencv-core-dev` only (18.04 ships the CMake config in
   `libopencv-dev`), so I installed `libopencv-dev`. Then `uwds_test` and `testing/cpp/basics` failed to compile:
   `uwds.hpp:86: error: 'underworlds' was not declared in this scope`, `'Node' is not a member of 'uwds'`,
   `'NODELOCK' was not declared`, `invalid use of incomplete type 'class uwds::Scene'`. The public C++ API is
   unfinished upstream. Only the `uwds` target (libuwds.so) is built (`-DENABLE_TESTS=OFF`, `make -j3 uwds`).
4. First run with Ubuntu's `python3-pyassimp` (assimp 4.1): 27/29. `model_loading.test_facing_property` and
   `spatial_relations_test.test_spatial_relations_perspective` failed. Listing the assimp node tree of
   `spatial.blend` showed `_face.001` twice under `Main`, `_face` twice under `ToNorth`, and `_face.002` missing.
   This is an assimp 4.1 Blender-importer bug. libuwds.so also failed to load:
   `undefined symbol: _ZTIN6google8protobuf2io20ZeroCopyOutputStreamE` (CMake links protobuf/gRPC++ only into
   the executables), so the check now preloads `libprotobuf.so.10`, `libgpr.so.3`, `libgrpc.so.3` and
   `libgrpc++.so.1` with RTLD_GLOBAL. It then loads fine and exports 104 `uwds::` symbols.
5. assimp v5.0.1 from source (upstream CI builds assimp master): 19/29. The loader breaks on
   `m.material.properties["diffuse"]` and raises
   `RuntimeError: I do not know how to normalize this camera orientation`. Too new.
6. assimp at the master commit of 2018-06-29 (`1feb0d1`, one month after underworlds 0.3.0) from source, with
   its PyAssimp: the Blender child objects are imported correctly (`Main/_face.001`, `ToWest/_face.002`) and
   both spatial-relation tests pass. `test_facing_property` still fails deterministically (4/4 runs). The test
   expects `facing` on `ToNorth` of `facing.blend`, whose marker object is named `face`, but the loader only
   uses children named `_face` (`loader.py:223`). It also expects `facing` on `ToNorth` of `spatial.blend`, which
   has no `_face` child. Relaxing the name check (a diagnostic run only, not kept) fixed the first assertion and
   then failed on the second, which confirms a test/data mismatch.
7. Racy tests: the full-suite runs showed single failures in `topology` (equal timestamps,
   `assertLess(t, t)`), `nodes.test_removing_nodes` (`2 != 3`), `model_loading.test_anchoring` (node not yet
   propagated), `edit_tools_test` and `spatial_relations_test.test_spatial_relations_perspective`. Running
   `edit_tools_test` 6 times alone gave 1 failure, with a server-side
   `KeyError` in `server.py deleteNodes -> _update_current_links` (`ERROR:root:Exception calling application`).
   These are upstream races (fixed 50 ms propagation waits; invalidations in flight). `docker/run_suites.py`
   runs the same suite list as `run_tests.py`. It re-runs a failing suite at most twice and prints and counts
   every re-run. `test_facing_property` is the only test it lists as a known upstream failure.
8. `docker/cascade_demo.py`: `WorldProxy.copy_from` still uses the ZeroMQ-era `rpc.send_json`, which the gRPC
   stub does not have (and `clients/flying_filter.py` has a syntax error). The filter client therefore copies
   the selected nodes itself, with world transforms re-parented to the root of the new world.
9. Image runs as non-root user `uwds` (tested). Demo runs after the final changes: 4 runs, all `RESULT: PASS`.
   Suite re-runs needed per demo run: 1 (`edit_tools_test`), 2 (`spatial_relations_test`), 0, and 1
   (`edit_tools_test`, the run shown below).

## Result

```
[demo] 1/3 upstream Python unit tests (all suites of testing/run_tests.py, under Xvfb)
[suites] known upstream failure: test_facing_property (model_loading.TestModelLoading)
[suites] edit_tools_test: test_edit_nodes (edit_tools_test.TestEditTools) failed, re-running the suite (1/2)
| suite                              | tests | run | known fail | other fail | OK |
| basic_server_interaction           |     1 |   1 |          0 |          0 |  1 |
| topology                           |     1 |   1 |          0 |          0 |  1 |
| core                               |     2 |   2 |          0 |          0 |  2 |
| nodes                              |     6 |   6 |          0 |          0 |  6 |
| parenting                          |     4 |   4 |          0 |          0 |  4 |
| waitforchanges                     |     1 |   1 |          0 |          0 |  1 |
| timeline                           |     3 |   3 |          0 |          0 |  3 |
| model_loading                      |     5 |   5 |          1 |          0 |  4 |
| spatial_relations_test             |     2 |   2 |          0 |          0 |  2 |
| edit_tools_test (re-run 1x)        |     3 |   3 |          0 |          0 |  3 |
| visibility                         |     1 |   1 |          0 |          0 |  1 |
| TOTAL                              |    29 |  29 |          1 |          0 | 28 |
[suites] 28/29 tests passed, 1 known upstream failure(s), 0 other failure(s), 1 suite re-run(s)
[demo] python tests: OK
[demo] 2/3 C++ client library (libuwds.so) loads
[demo] libuwds.so: OK (104 uwds:: symbols)
[demo] 3/3 cascading worlds + situation assessment
[cascade] world 'base': 13 nodes
[cascade] world 'filtered': 5 nodes (Below, Inside, Main, OnTop)
[cascade] situation: isbelow(Below, Inside)
[cascade] situation: isbelow(Below, Main)
[cascade] situation: isbelow(Below, OnTop)
[cascade] situation: isbelow(Inside, OnTop)
[cascade] situation: isin(Inside, Main)
[cascade] situation: isontop(OnTop, Main)
[cascade] timeline of 'filtered' seen by a new client: 6 situations
[cascade] timeline of 'base': 0 situations (untouched)
[cascade] RESULT: PASS
[demo] RESULT: PASS
```

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/underworlds-robot__underworlds.git
cd underworlds-robot__underworlds
docker build --progress=plain -t osrr/underworlds-robot__underworlds:demo .
docker run --rm --cpus=3 osrr/underworlds-robot__underworlds:demo
# keep the detailed logs: docker run --rm -e UWDS_OUT=/out -v <dir>:/out ... (writable by uid 1000)
```

No GPU or data download is needed. The build fetches assimp from GitHub (pinned commit) and takes about
10 minutes with 3 cores.

## Limitations / notes

- `partial`: the C++ client API (`uwds_test`, `testing/cpp` gtest) does not compile upstream. Only `libuwds.so`
  is built, and it is checked only by loading it. One upstream Python test (`test_facing_property`) fails
  because of the bundled data. The paper's robot applications (ROS/TF bridge, skeleton tracking, physics and
  perspective filters in other repositories, live viewers) were not run. The paper reports no quantitative
  results to compare with.
- The test suites race: single tests fail in about 1 of 6 runs because of fixed 50 ms propagation waits and a
  server-side `KeyError` in `deleteNodes`. The demo re-runs a failing suite at most twice and prints every
  re-run, so a PASS can include re-runs.
- The assimp version matters a lot (4.1 and 5.0.1 both break tests). The image pins the 2018-06-29 master
  commit, which matches what upstream CI would have built at release time.
- `WorldProxy.copy_from` (ZeroMQ leftover) and `clients/flying_filter.py` (syntax error) are broken upstream;
  the cascade example does not use them.
- `bin/underworlded` writes its log and pid file to fixed paths in /tmp (upstream code, unchanged).

## Reviewer note (2026-12-15)
Partial confirmed. The paper is identified from the OSRR list of IROS 2018 papers with code as "UNDERWORLDS: Cascading Situation Assessment for Robots" (10.1109/IROS.2018.8594094). Its abstract matches the README, and the authors match setup.py and the committers. The Python framework works: 28/29 upstream tests pass, and the cascading-worlds mechanism runs end to end. The paper has no numbers to compare. Not run: the C++ client (it does not compile upstream), the robot applications (ROS bridge and filters, in other repos) and the viewers. The test runner re-runs racy suites up to twice.
