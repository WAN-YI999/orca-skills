# FrameWink Creator Skill（审阅版）

面向 AI 自媒体创作者的可复用内容生产流程：从热点与原文证据、脚本分镜、视觉与代码动画到音频字幕、质量验收、定时发布和复盘。它是 Agent Skill，而非全自动发稿器。

## 目录与审阅重点

- `SKILL.md`：核心流程与权限门；
- `references/research-story.md`：选题阈值/真实指标、原文证据、口播结构；
- `references/visual-production.md`：白底证据卡、窗口高亮、画幅/时间轴、角色与程序动画；
- `references/audio-export.md`：仅授权音源、口播/SFX保留、字幕及 FFmpeg 操作；
- `references/launch-review.md`：发布前人工确认、平台审核、复盘；
- `references/toolbox.md`：工具选择与失败处理；
- `references/orca-workflow.md`：工作室多 Agent 分工、DAG、数据契约与迁移测试（非 Orca 已验证配置文件）；
- `assets/project-manifest.json`：原创假设示例；`storyboard.csv`、`analytics.csv`、`publish-review.md`：通用模板；
- `assets/animation-demo.html`：独立、无网络的原创 SVG 动画样例；
- `scripts/validate_manifest.py`：制作记录、来源、权利、时轴及发布批准一致性校验；
- `scripts/media_qc.py`：音视频探测、完整解码和 SRT 时轴检查；
- `tests/test_workflow.py`：可重复的标准库单测。

## 用法

把完整 `framewink-creator` 文件夹放入你的 Agent 所支持的 Skills 文件夹（例如 Codex/兼容平台的 `~/.agents/skills/`，实际以本机产品文档为准），按客户端方式调用 `$framewink-creator` 或通过上下文自动识别。无需对外授权或安装脚本。

用 Python 3.10+（脚本无第三方依赖）；媒体检查需系统可执行 `ffmpeg` 和 `ffprobe`。

```bash
python scripts/validate_manifest.py assets/project-manifest.json --stage review
python -m unittest discover -s tests -v
python scripts/media_qc.py --help
```

示例 manifest 仅供学习，不含可发布文件和授权，不通过 `publish` 门。任何检查通过只说明相应机械条件满足，不能证明版权/事实/平台审核已通过。真正发行需本人批准，具体外发仍用平台正常流程。

## GitHub 与许可证

建议以独立仓库 `framewink-creator-skill` 发布，也可作为已有 skills 合集的 `skills/framewink-creator/` 新增目录。仓库内容只有原创说明、模板和代码。推荐 MIT（仅覆盖原创文件；所有第三方工具、声音、图片、字体或平台素材仍归各自权利人）。作者需在公开前确认授权协议和署名；本审阅包尚未声明许可证、未推 GitHub。
