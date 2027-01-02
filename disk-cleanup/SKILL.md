---
name: disk-cleanup
description: "统一巡检或按授权清理团队 Mac、VPS 的磁盘缓存，读取 NAS 容量并核验逐机回执。适用于全局磁盘清理、磁盘不足和每日运维，排除个人电脑、业务删除和浏览器管理。"
---

# 统一磁盘维护

从 US-Mac Studio 的技能目录调用。现有 Brain 每日计划负责唯一一次全局调度。个人 MacBook 不接入。

- 查询、排查空间或范围不明时用 `/opt/homebrew/bin/python3 -I -B scripts/fleet.py`。单机追加 `--host 'XA-M1'` 等固定显示名。香港和杭州的只读盘点可能耗时数分钟。
- 明确获准清缓存后加 `--apply`。只执行下表的缓存策略。该模式不会重跑 Janitor。
- Brain 定时调用 `/opt/homebrew/bin/python3 -I -B scripts/fleet.py --daily --report`，包括美国工作站原有的 Janitor 每日策略。不要手动用 daily 补跑。其他时段需要文字报告可单独加 `--report`。

| 设备 | 自动动作和保留范围 |
|---|---|
| XA-M1、XA-M4 | 清理 30 天以上没有访问、修改或状态变化的 Homebrew 下载、pip HTTP 缓存和 npm 调试日志。跳过打开的文件、硬链接、符号链接、下载中和加锁文件。 |
| US-Mac Studio | 普通缓存排除 Homebrew。每日沿用已部署 Janitor 独立版本、SHA256SUMS、运维仓及引用根保护。包括旧日志、旧 Claude 会话、临时目录、npm、brew、开发残留、分支、受管工作树和停止的容器。既有进程巡检与周构建缓存策略保持独立。 |
| XA-Nas | 只读 /volume1 容量和系统内存。不扫描共享目录，不迁移或删除。 |
| US-Brain、US-Speed | apt-get autoclean 仅清失效下载缓存。 |
| HK-VPS、HZ-VPS | 复用已安装的 zenithjoy-hk-disk-cleanup 和 zenithjoy-hz-disk-cleanup 共用脚本，版本校验后运行 --audit 或 --apply-safe。写模式清 APT 下载和超过 30 天的归档 journal，前后检查对应服务。镜像、发布资料、数据库、卷、备份及工作进程不交给自动清理。 |

保留 SSH 已登记身份与主机校验。不得把未知主机、用户输入或模型输出拼成清理命令。升级依赖时重新核对原技能和脚本差异。遇到连接、发行文件、服务状态异常或结果未知，保留失败行和复测数据，按单机只读核对原回执，不重复删除。需要处理专项镜像或卷时另按对应原技能核实授权与恢复依据。

先读 Brain 任务结果的 JSON，再看 Agent 简报。核对每台的 started_utc、ended_utc、before、action、after 和 status。delta_KiB 为可用空间变化，负值可能来自并发写入。NAS 只读。内存压力只报告，不杀进程或重启。Agent 不参与执行决策。非零退出先按设备检查，禁止整单盲重试。隔离回归用 `python3 -B scripts/test_disk.py`。

## US-Brain 双盘核查

每日入口和单机只读入口都检查系统盘及独立数据盘 `/mnt/openclaw_data`。分别报告可用空间和净变化。挂载缺失、备份位置异常、缺少有效体积基准时，标明未完成并跳过写入。系统盘 APT 包净减少为零时明确本次没有减少包缓存。内存和 IO 压力按全机指标报告，不能仅凭压力归因某块盘。

数据盘只读汇总异地备份。以最近三份中的最大体积估计下一份，按现役备份程序预留 5 GiB，计算不清退、不计其他新增写入时还能容纳的份数。剩余两份以内、使用率达到 85% 或 IO full avg60 达到 5% 时报告风险。核对原备份程序的写入、校验、轮换顺序。不得从本入口删除备份、数据库、恢复资料、发布归档或容器。若需调整保留期或容量，单独按用户选择执行。
