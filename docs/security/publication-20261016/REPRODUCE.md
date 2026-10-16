# Reproduce the local replacement test

Use an empty scratch directory on macOS arm64. Original archives/assets stay
read-only. Obtain `libsndfile-1.2.2.tar.xz` from the pinned source supplement or
[official release](https://github.com/libsndfile/libsndfile/releases/tag/1.2.2).
Expected archive SHA256:
`3799ca9924d3125038880367bf1468e53a1b7e3686a934f098b7e1d286cdb80e`.

Extract it into `native-source`. In `src/sndfile.c`, change only the non-experimental
`sf_version_string()` return from `PACKAGE_NAME "-" PACKAGE_VERSION` to
`PACKAGE_NAME "-" PACKAGE_VERSION "-osvox-relink-test"`. Preserve the patch with
the output. This is a deliberately identifiable modified version.

```sh
cmake -S native-source/libsndfile-1.2.2 -B native-build \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DBUILD_SHARED_LIBS=ON \
  -DBUILD_PROGRAMS=OFF -DBUILD_EXAMPLES=OFF -DBUILD_TESTING=OFF \
  -DENABLE_EXTERNAL_LIBS=OFF -DENABLE_MPEG=OFF \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_DISABLE_FIND_PACKAGE_PkgConfig=OFF
cmake --build native-build -j 4
```

The local run used AppleClang 21.0.0.21000334. The test library's SHA256 was
`829703c6e6825689e7f0a2c8066c9e75ff0f08171eed6598aad6f606fcdcbb99`;
different paths/toolchains may produce different bytes. No byte-for-byte
reproducible build claim is made. This limited PCM test disables optional
codecs; a general-purpose replacement should retain the required codec support
using all seven sources and the preserved upstream build recipe.

For each original helper, run `scripts/relink_qwen_soundfile.py` as documented in
README.md. The resulting executable preserves its original server member.
Confirm `codesign --verify --strict` and `--help` both succeed.

To reproduce the separate frozen-module load diagnostic, compile the following
entry under **CPython 3.12** (matching the CArchive cookie), not the system's
Python 3.14. Use the `repack()` utility on another unsigned scratch copy to
replace `b'server'` with `marshal.dumps(compile(probe, 'osvox-relink-probe', 'exec'))`,
then ad-hoc sign and strictly verify that copy. This diagnostic changes the
server entry and is not the ordinary library-only replacement output.

```python
import io
import json
import numpy as np
import soundfile

assert soundfile.__libsndfile_version__ == "1.2.2-osvox-relink-test"
samples = np.array([0, 1000, -1000, 32767, -32768], dtype=np.int16)
buffer = io.BytesIO()
soundfile.write(buffer, samples, 16000, format="WAV", subtype="PCM_16")
buffer.seek(0)
actual, rate = soundfile.read(buffer, dtype="int16")
assert rate == 16000 and np.array_equal(actual, samples)
print(json.dumps({"library_version": soundfile.__libsndfile_version__,
                  "wav_roundtrip": True, "listener_started": False,
                  "model_loaded": False}))
```

Run each diagnostic copy with a scratch HOME and `HF_HUB_OFFLINE=1`,
`TRANSFORMERS_OFFLINE=1`. It has no server/model/microphone entrypoint.
The initial sandbox denied PyInstaller's semaphore initialization (`semctl:
Operation not permitted`); a scoped local execution approval allowed the
successful runs without changing system settings.

For the complete v4.2.8.1 app signature test, extract the original ZIP into one
scratch directory, copy the app into a second directory, replace only that
copy's `Contents/MacOS/qwen3-asr-server`, and run:

```sh
codesign --force --deep --sign - '/scratch/modified/Vox Agent.app'
codesign --verify --deep --strict '/scratch/modified/Vox Agent.app'
'/scratch/modified/Vox Agent.app/Contents/MacOS/qwen3-asr-server' --help
```

Never run these commands on the original release asset or installed app.
Do not disable Gatekeeper, SIP, library validation, or other system controls.
