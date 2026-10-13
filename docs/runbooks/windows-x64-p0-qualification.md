# Windows x64 P0 验收：准备与操作

2026-10-13（Asia/Shanghai）。这是具名操作员手册，不是PASS报告；所有命令在独立源码目录运行，不开启正式用户的DPAPI pilot。

## 准备

1. 一台原生Intel/AMD x64 Windows PC；ARM64上的x64仿真不替代本项。记录OS/build、CPU、操作员、日期。
2. 用户A、用户B两个不同Windows账户；B用标准账户，不以A身份运行。密码只在Windows本机输入。
3. MSVC Rust工具链、Visual Studio C++ Build Tools及Windows SDK、Git；完整桌面验收另备Node/npm、WebView2。依据[Tauri官方前置条件](https://v2.tauri.app/start/prerequisites/#windows)。依赖版本服从项目lock，首次本地下载后复用缓存。
4. 本地候选bundle及SHA256清单（`/Volumes/AIMATE_WORK/CI/osvox/controller/p0-20261013/`），通过现有Tailscale/SFTP或USB复制。bundle仅含main后的源增量，需有main `f2ddb2b1cd20607808efc676755c6f341804ebfa` 的仓库。
5. 私有证据目录；另选一个两用户可读的**新synthetic密文目录**。不要使用`.voxagent`、LocalAppData正式数据库、用户密钥目录或真实飞书会话。

## 取源与核对

在用户A的PowerShell，先核对bundle SHA与独立清单，再在新的仓库副本内：

```powershell
Get-FileHash C:\Vox-P0\windows-p0.bundle -Algorithm SHA256
git bundle verify C:\Vox-P0\windows-p0.bundle
git fetch C:\Vox-P0\windows-p0.bundle refs/heads/codex/core-backlog-reconciliation:refs/heads/qualification-p0
git switch qualification-p0
git rev-parse HEAD
rustc -vV
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber
Get-CimInstance Win32_Processor | Select-Object Name
```

HEAD必须等于候选清单`sourceCommit`；未发布到GitHub的本地候选不能用GitHub main冒充。若没有仓库，先取得osborn-studio/osvox main的完整副本（这是Git下载，不触发Actions）。不要提高预算或dispatch测试workflow。

## A：真实DPAPI与二进程

```powershell
cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked --lib context_keys::dpapi::tests::real_dpapi_roundtrip_wrong_entropy_and_tamper
if ($LASTEXITCODE -ne 0) { throw "DPAPI failed" }
cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked --test dpapi_native native_key_and_encrypted_record_reopen_in_second_process -- --exact
if ($LASTEXITCODE -ne 0) { throw "Second process failed" }
```

要求真实保护/解密、错误entropy与篡改拒绝、退出后子进程重开原key/record通过。无需飞书凭据或系统密码参数。失败保留日志，不通过换fake provider解决。

## B：真正跨用户拒绝

用户A设置一个尚不存在的共享synthetic目录路径，例如：

```powershell
$env:VOX_DPAPI_FOREIGN_FIXTURE = 'C:\Users\Public\vox-p0-synthetic-20261013'
cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked --test dpapi_native export_synthetic_foreign_user_fixture -- --ignored --exact
if ($LASTEXITCODE -ne 0) { throw "Fixture export failed" }
Remove-Item Env:\VOX_DPAPI_FOREIGN_FIXTURE
```

该用例只生成synthetic随机密钥及DPAPI密文，确认A可以解密，并写public key-id/hash。用文件属性允许B**读取**该synthetic目录（只改这个目录，不改真实App/用户profile ACL），记录原cipher SHA。保持bundle/源码对B可读。

注销/切换至用户B，启动B自己的PowerShell，在同一候选源码运行：

```powershell
$env:VOX_DPAPI_FOREIGN_FIXTURE = 'C:\Users\Public\vox-p0-synthetic-20261013'
cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked --test dpapi_native different_user_cannot_unwrap_fixture -- --ignored --exact
if ($LASTEXITCODE -ne 0) { throw "Cross-user qualification failed" }
Remove-Item Env:\VOX_DPAPI_FOREIGN_FIXTURE
```

用例会先确认文件可读和hash一致，再要求DPAPI打开失败、cipher原字节不变。**ACL拒绝、坏cipher或仍在A身份下运行都不能算跨用户PASS**。两个操作员用例默认ignored，普通全套测试绿不关闭此门槛。

## 后续安装版门槛

源码fixture通过后，仍要独立验证OS Credential Manager锚点、team/private App接入、NTFS中断恢复、标准用户安装/升级/回退、真实麦克风/热键/HUD。当前不要求你开`VOX_AGENT_CONTEXT_DPAPI_PILOT=1`或覆盖现有安装；先把上述脱敏结果交回，再冻结安装候选与独立数据目录。

## 回传

只提供源SHA、OS/build、CPU、A/B操作员代号（确认不同账户）、命令退出码、A可解密/二进程成功/B可读但不可解密/字节未变的结果及脱敏日志引用。不要提供密码、keyfile内容、token、完整用户profile或真实音频。保留synthetic fixture及证据直到审查完成；清理只限你明确创建的该目录。
