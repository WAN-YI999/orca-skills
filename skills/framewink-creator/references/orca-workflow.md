# 多 Agent 可移植工作流（Orca 工作室参考）

这里是编排契约，不是声称已经验证的 Orca 导入文件。不同版本的 Orca 角色创建、任务依赖、工具授权、调度、技能加载、变量格式可能不同。核实当前官方文档/实际界面后再映射，禁止伪造 config 并称可直接导入。可以先使用同一 Skill 分配角色，再将下述 DAG 逐步移植。用户也可以由一个 Agent 顺序执行全部角色；无需为每条视频创建大量 Agent。

## 角色

| 角色 | 输入 | 输出 | 权限/停止门 |
|---|---|---|---|
| 运营总监 / Editor | 用户目标、账号定位、过去数据、主题方向 | brief、成功指标、审批决定、分派 | 实际外发由用户确认；保留主线、不得假设素材权限 |
| 选题研究 / Researcher | brief、时间区域、平台约束 | verified_trends.csv／来源卡、事实及争议、候选清单 | 只读公开资料、缺数字不臆造；按可核实数据排序 |
| 脚本与导演 / Writer | approved brief、verified claims、原素材 | 最新口播、证据 ID、分镜、时间轴、配音任务、视觉说明 | 事实待核查、观点/翻译区分；主题确认前不渲染完整片 |
| 制作 / Producer | script、storyboard、rights manifest、视觉风格、授权素材 | 可编辑工程、画面、VO/BGM/SFX分轨、SRT、样片与成片 | 不超支、不换模型/账号、不采集保护素材；缺授权转阻塞 |
| 质量核查 / QC | 制作源+输出、事实与版权记录、用户需求 | 代码实测、逐镜头 QA、媒体解码、手机审片、修订要求 | 不能以脚本测试替代人工核查；失败返回责任角色修复 |
| 发布与复盘 / Operator | 本人已确认 master、publish-review、发布日期、账号 | 确认后的平台状态、真实定时/发布结果、analytics | 发稿前最终批准门；不自动绕审、删除草稿或付费；平台状态只按可见提示 |
 
## 顺序与并行

```text
brief → research {热门候选 & 事实核验} → approve topic
      → script + storyboard → approve sample/style
      ├─→ original visuals / authorized images & footage ─┐
      ├─→ VO / SFX / authorized BGM ──────────────────────┼→ compose / render → technical QC → human visual/audio/content review
      └─→ covers (after title/style confirmed) ────────────┘                                       │
                                                 revision only of affected assets/scene/track ←─┘
      → package master + mobile preview + editable source + manifest
      → user approves exact publish configuration → platform normal review / schedule
      → analytics observations → next brief
```

研究与不同来源证据可并行，素材搜集与可控的动画层、声音制作可在脚本/风格确认后并行。场景绑定到 scene IDs、绝对起止时间、证据 IDs 及素材 IDs；同一项目只允许负责合成的 Agent 写最终母版。需要对不同题目/独立镜头批处理时，按独立 brief 切分，主 Agent 最后统一审片/排序。按职责写入不同目录，勿共享覆盖同名文件，勿在用户电脑同时争抢 GUI。

## 数据交换契约（模板）

- brief.md：内容目标、受众、平台、允许的工具/预算、时间/画幅、用户已确认及明确禁止事项、成功指标。
- claims.json：claim ID、原话/精确来源、日期、验证状态、限制；只有验证项可进入正式事实稿。
- storyboard.csv：scene ID、起止秒、字幕/VO、画面动作、证据和素材引用、SFX、过渡、核验项。
- project-manifest.json：版本、素材授权、场景、输出 SHA256、QA 状态、发布配置与人工确认签名。脚本只校验结构及一致性。
- master.mp4 与 mobile-review.mp4：明确哪个是成片/哪个是审片，分轨、可编辑工程可另附；将文件存入用户批准的工程空间。
- publish-review.md：最终实际可见字段；没有本人批准就停在草稿，任何实质变更需要再次确认。
- analytics.csv：记录真实数据及快照时间，下一轮用证据而非感觉比较。

## Orca / GitHub 集成

建议在现有 Skills 合集新增 `skills/framewink-creator/` 整目录，不修改既有 skill 或 Orca 配置，README 如需更新另加一行导航。每个工作室角色引用同一 skill，按角色触发对应 references；把实操账号、路径、API、素材、保留期、安全确认规则留在用户自己的私有配置中，绝不把它们写入公开仓库。

如果已知安装目录，将用户选定的 skill 文件夹正常复制/安装至其客户端明确支持的 skills 路径；先在隔离的测试工作室验证发现/加载、输入输出、授权门与只读工具调用，后迁移现有工作室。GitHub 公开前本人检查所有文件、权利、许可证和可见性。首次验证可用 `assets/animation-demo.html` 与样例 manifest，未审批的 demo 不可能同时成为公开稿。可直接复用上述职责、DAG、契约和模板；实际 Orca 文件格式需在目标版本中核验，不能宣称一键导入已测试。
