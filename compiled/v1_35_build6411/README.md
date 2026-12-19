# compiled/v1_35_build6411

**Not recommended for live trading** (see the repository `README.md`). This build only shows that the source compiles. The EA has not been run in the Strategy Tester or on a chart. Its default `RiskPercent` is 0.75, and it has no demo-only guard. Use a preset from `presets/`, the Strategy Tester and a demo account only.

Compiled on 19 December 2026 from `XAUUSD_Loma_TrendPullback.mq5` (v1.35 final, commit `9b0dddf`, sha256 `3ddbea66b24897b012b3d8a01ee1c9e9bf5c34f8979353dde57502b9afb939c0`) with `EVK/MQL5/Include/EVK/EVK.mqh` (sha256 `c75aa4c3a66f26552c0c82d51f7974ee74f7eb2f842d4d360c9c0998afa79221`). Compiler: MetaEditor 5.0.0.6411 (MetaTrader 5 build 6411) under Wine 11.0 on Linux.

| File | What |
|---|---|
| `XAUUSD_Loma_TrendPullback.ex5` | The compiled EA. 154,580 bytes, sha256 `ba561729aaa74d16f8fd17d9b9b314f7b04d3bce18f323d697a9a524800ab455`. |
| `XAUUSD_Loma_TrendPullback.compile.log` | MetaEditor's log of this build, converted from UTF-16 to UTF-8 with the blank lines removed. Its last line is `Result: 0 errors, 0 warnings, 1953 ms elapsed, cpu='X64 Regular'`. The log does not contain the hash of the source. |

- Builds of the same source differ from each other in bytes and mostly in size (in 24 consecutive builds on 19 Dec every hash was different; sizes of all builds that day: 153,514 to 155,478 bytes). Do not use the `.ex5` hash or size to check a rebuild. Check the log and the source hash.
- A terminal older than build 6411 may refuse this `.ex5` (not tested). The guides record that v1.33 was compiled in MetaEditor build 6302, so the user's terminal may be older. Then compile the `.mq5` in your own MetaEditor: copy `EVK.mqh` to `MQL5\Include\EVK\` first, then press F7.
- How it was compiled, and the pitfalls: `tools/wine_mt5/README.md` and `AGENTS.md`, section 3.
