# 原生 P-Stack 交付

按用户要求“凡是跟 P-Stack 重叠的都不需要，平行全部弄完”。中央 zenithjoy-skills 唯一目标是 /dev 直接调用固定 P-Stack 原生 Babysit/watch-pr 和 Shipping，去除自建看护方式、重复 CI 轮询、MERGE_READY 前置判断、engine-ship 的额外交付编排。只保留团队独有的原单单人执行权与续租、候选/证据/终态写回读回、仓库保护、历史兼容和授权边界。禁止新写一套判定或降级校验。核对 hooks、发行清单、测试、可执行资源和安装适配。原生脚本位于 ~/.local/share/pstack-upstream-20261108/pstack/skills/poteto-mode/scripts/watch-pr/watch-pr，已对 #7401 观察到 READY，需校验固定版本和完整依赖且在干净发行可用。适配保持下游旧版本可接续，不改其他仓和生产机器。按当前固定 /dev 单独用 Codex 编写、独立验证者实跑、开PR、看护、通过后普通受保护合并并按原单结单。当前单的交付仍按变更前的固定技能发行。禁止改 GitHub 保护、客户数据和生产服务。

## 验收
- 增加并验证回归，证明不再等待团队 MERGE_READY 或自建 CI 决策
- 原生 watch-pr 对真实 PR 可运行，状态模式不误当通过，留原单所有权与回执
- 两种干净发行验证、独立验证、CI、合并并读回主线
