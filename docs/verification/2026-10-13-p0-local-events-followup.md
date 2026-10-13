# P0 无真机后续：本地事件与操作员候选

日期2026-10-13（Asia/Shanghai）。用户已选择仅本地告警事件；没有邮件/webhook，没有自动observer部署或新增Actions。

- 恢复fence修复两项实际边界：已有conversation outbox时必须提供同root的store；从identity/session/device三种来源发现全部用户，避免缺identity映射的旧会话漏撤销。合成runtime测试先失败、修复后通过，原始库未修改。
- CLI新增`--events-jsonl`：私有常规文件、本地文件锁、完整写与file/parent fsync后ack；满8MiB/写失败保持待送，不覆写/丢弃incident。断电/失败的尾行保留，重试从新行开始；读取者须忽略/记录坏尾行、按观察者+id去重。无外部发送。
- 真正跨用户native helper默认ignored且缺显式synthetic路径时报错，不以空返回PASS冒充验收；A创建新synthetic随机key、确认能开并记录hash，B先验证能读取原cipher/hash再要求不能开。源文件实际编译目标Windows x64 MSVC通过；真机NOT_RUN。
- 本机扩大checker包含生产`context_keys/mod.rs`、DPAPI、KeyRing和native二进程/两用户fixture，而非仅FFI stub；单独checker不代表全Tauri Windows构建。Clippy通过，Ruff/diff通过。
- 本轮166项关联Python通过；CLI实际synthetic smoke首轮写1本地event并清空pending，再次运行写0；未重复全平台构建或GitHub CI。

操作手册：[Windows x64准备与命令](../runbooks/windows-x64-p0-qualification.md)、[异地恢复准备与阶段步骤](../runbooks/offsite-isolated-recovery.md)。Windows source bundle及hash放在私有evidence目录`/Volumes/AIMATE_WORK/CI/osvox/controller/p0-20261013/`；只含main之后的源码增量，未复制凭据/数据库。

注意：真实备份验证器只检查后清理临时副本，没有安全stage/live cutover命令。先取得确切backup inventory，再冻结真实恢复候选；不通过盲解包去填这个缺口。异地secret托管、真实RPO/RTO、完整恢复候选、Windows原生/安装/跨用户、独立observer持续运行均未验收，P0不标全部完成。
