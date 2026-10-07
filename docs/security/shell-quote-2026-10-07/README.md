# Compatible shell-quote security update

2026-10-07 Asia/Shanghai. Official GHSA-pqg4-j6r4-53mv affects >=1.8.4 <1.11.0; installed 1.9.0 is updated to registry 1.12.0 within react-devtools-core ^1.6.1. Only lock version/resolved/integrity changes; no force update, override, framework change or audit waiver.

osstack run_3c7a7d62-23ce-4d73-a433-682cf48a4e59 passed clean mobile npm ci, typecheck, full tests and diff check. Fresh npm audit reports 16 high, zero critical/moderate; shell-quote absent. Root braces <=3.0.3 and node-forge <=1.4.0 still have no official patched versions on today's GitHub advisory/registry refresh. Full security gate remains failing. A framework fork/replacement preserving matcher/certificate behavior needs separate engineering/product assessment; no feature removal or silent fake-package substitution adopted.

Requested bounded Claude CLI --model claude-sonnet-5-5 review timed out at45s and was terminated, exit143; no modelUsage/canonicalModel/cost returned. NOT_PASS, actual execution model unknown; no model fallback or retry. Raw outputs preserved.
