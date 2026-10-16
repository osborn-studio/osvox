# Publication remediation — 2026-10-16

Status: **private; publication blocked**. These results do not authorize making
unresolved audio history public or imply that a source supplement was uploaded.

The subsequent final package review is in `FINAL-ENGINEERING-REVIEW.md`. It
adds a successful offline seven-component native build and 15 generated-data
codec checks across the three helper variants, corrects v3 inventory/procedure
gaps and identifies the PR's existing approval gates. The original historical
environment remains a provenance limitation rather than an automatic demand
to rebuild it before using the tested object-code replacement route.

## Changes and verified results

The current SenseVoice WAV/NPY fixtures now contain a reproducible mathematical
triangle wave. See `macos/sensevoice-server/TEST_AUDIO.md`. Repeated generation,
container properties and equality of all 96,000 PCM samples were checked.

All six historical assets already include the complete 26,518-byte LGPL text
in `_soundfile_data/COPYING`. Its SHA256 is
`ad01ea5cd2755f6048383c8d54c88459cd6fcb17757c5c8892f8c5ea060f6140`.
The earlier claim that this license text was absent is withdrawn.

The six assets contain three distinct frozen helpers:

| Asset IDs | Helper SHA256 | Matching server source commit |
| --- | --- | --- |
| 628095448, 625021453, 622050032, 621929682 | 97cbef3d95900398be96987b0f775d787527e178a2fd2a8015d505af50ed1dfb | e5464d9918a9b1215ac92e297da6b84df1dcaf2b |
| 595824633 | b2ca797fe167814b03193b3a2f9d8f91081aff255c90c192b2d14d2fd97978b2 | 60f83821117676b70630658afcfc3cfb5c2f7108 |
| 590729188 | f09042e2f673472a50c5d21b6602e72b3efd24b6262a4a0e032204c53402a1cd | 60f83821117676b70630658afcfc3cfb5c2f7108 |

`source-bytecode-correspondence.json` records compilation with CPython 3.12.13
and comparison of recursive code objects, including instructions, constants,
names, flags, line and exception tables. Only filesystem filename fields were
excluded. This establishes server-source correspondence; it does not recover
the exact historical Python patch version, wheel lock, PyInstaller command,
generated spec or custom hooks. Older freezes must not be applied to newer
helpers whose dependencies differ.

`scripts/relink_qwen_soundfile.py` replaces only the embedded libsndfile member
in a new copy, preserving every other archive member's packed bytes and metadata.
It updates the Mach-O string table and final segment sizes, applies an ad-hoc
signature and verifies it strictly. It accepts only the three audited input
hashes, refuses existing output paths and leaves the original helper unchanged.

All three variants passed archive-preservation checks, signing and execution of
their unchanged server's `--help` on this Mac mini. See `relink-verification.json`
and `helper-bootstrap.json`. This is a local execution check, not notarization
or a physical-device release qualification.

A separate diagnostic copy of each variant loaded a source-built libsndfile
1.2.2 with version string `1.2.2-osvox-relink-test`, then wrote/read synthetic
PCM16 WAV in memory through its own frozen soundfile/NumPy modules. All three
passed. See `modified-library-load-verification.json`. Those copies replace the
server entry with diagnostic code compiled under Python 3.12; they are not
release artifacts. Initial diagnostic code compiled under system Python 3.14
was incompatible and crashed; the corrected version passed for all three.
The modified test library disabled optional external/MPEG codecs. These tests
cover PCM loading and bootstrap, not every compressed codec, ASR inference,
model loading or the complete signed app. No microphone, model, listener,
external provider or paid CI was used.

## Using the library replacement tool

Work on a separate copy of a release helper and build an interface-compatible
arm64 libsndfile using the corresponding sources and codec build recipe. Supply
the resulting library to:

```sh
python3 scripts/relink_qwen_soundfile.py \
  --helper /path/to/original/qwen3-asr-server \
  --library /path/to/modified/libsndfile.dylib \
  --output /path/to/new/qwen3-asr-server
/path/to/new/qwen3-asr-server --help
```

Python 3.11+ and macOS `/usr/bin/codesign` suffice for archive replacement; no
historical Python/PyInstaller installation is required. The embedded Python
and all unchanged frozen modules remain in the copied helper. The diagnostic
bytecode test requires a compiler matching the embedded Python 3.12.

For a user-modified app, replace the helper only inside a separate app copy and
re-sign that copy with an identity under your control, then validate its loading
and behavior. For v4.2.8.1, a separate complete app copy passed ad-hoc re-signing,
`codesign --verify --deep --strict`, and the replaced helper's `--help` from its
actual `Contents/MacOS` location. The native release-source resolver prefers this
sibling helper. The GUI and model inference were not launched; older complete
app variants have not been exercised.
Ad-hoc signing does not preserve the original distributor identity or provide
notarization. No system security setting needs to be disabled.

## License mechanism and remaining work

The candidate mechanism is [LGPL-2.1 §6(a)/(d)](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html):
same-place access to corresponding library source, modifications/build scripts
and the work using the library in relinkable object and/or source form. The
frozen object code can supply the work-using-library portion if the complete
replacement path and all required materials are delivered. This is an
engineering interpretation of the text, not an independent legal clearance.
Merely using a dylib does not establish §6(b). No three-year source offer under
§6(c) is made.

The existing MIT terms permit modifications; relevant LGPL permissions include
modification for personal use and reverse engineering to debug modifications.
The native LGPL library and its statically linked codecs retain their own
licenses; python-soundfile's BSD license is separate. Native binaries match
the official soundfile 0.14.0 wheel apart from code-signature/linkedit metadata,
and its pinned upstream recipe identifies the seven corresponding source
versions. Preserve all copyright, codec notices, source archives and recipe
patches in any final supplement.

All seven source archives were freshly fetched over HTTPS from the pinned
upstream release locations or their recorded SourceForge release mirrors;
all SHA256 values match the candidate package. Generic SourceForge endpoints
returned 403, while their recorded release mirrors succeeded. This validates
current upstream download consistency, not detached-signature authentication.
See `source-refetch-verification.json`.

Before publication:

1. Resolve rights for the former audio samples still reachable throughout Git
   history. Current-tree replacement does not remove them. No history rewrite,
   force push, ref deletion or release-asset replacement is authorized here.
2. Finalize and challenge-review the same-release supplement, including complete
   library/codec sources, source provenance, preserved upstream recipe and
   actual relinking utility/evidence. Historical full environment restoration
   remains incomplete; the tested object-code route avoids requiring that
   restoration merely to replace the library, but is not a claim of bit-for-bit
   rebuild reproducibility.
3. Validate the complete modified app's helper selection, signature and load
   behavior and cover interface-compatible codec replacement as needed.
4. Obtain the requested specific approval for supplementary release operations,
   then append the final bundle and prominent notice beside each of the six
   assets. Existing binaries must not be removed or replaced.
5. Recheck the remote diff, new files and final download accessibility, then
   change visibility and verify anonymous access. These final actions have not
   happened.
