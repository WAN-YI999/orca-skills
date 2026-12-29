# AI Music & MV Production

面向原创音乐、授权音频编辑和视觉 MV 的可复用 Agent Skill。包含真实工作流抽象后的六个阶段：立项与溯源、原创创作或合法素材编辑、音轨处理、母带、MV与歌词字幕、QA和人工发布确认。

## 使用

复制本目录到支持 Agent Skills 的客户端或工作室项目，按该客户端文档加载 SKILL.md。调用时提供目标、资产权限及预期交付，而不是上传不必要的音乐文件。无需安装音频软件即可运行计划校验，Python 3.10+。

    python -m unittest discover -s tests -v
    python scripts/validate_plan.py assets/production-plan.json --stage review

示例仅虚构元数据，无媒体、歌词、旋律、特定声线、音频特征样本或模型；publish 应失败。工具参考不表示已安装、模型许可已核实或服务可用。自动测试不能取代人工版权和听感确认。源作品、原始录音、模型以及第三方内容均不在本仓库；不额外声明第三方许可。

## 目录

- SKILL.md：任务触发及操作主线
- references/：授权、音频、视频字幕及工具质量方法
- assets/：生产计划与字幕结构模板
- scripts/：无网络、无媒体处理的计划门禁
- tests/：自动测试与人工核查
