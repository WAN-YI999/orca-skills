# 音频、字幕和 FFmpeg 导出

## 先确认音源与使用范围

旁白优先用户自录或具有使用许可的声音；不要化用未经授权的第三方声音，更不应把私人审片许可当商用许可。BGM仅来自用户上传/授权库可访问素材、公共领域合法版本或原创生成音乐。不能从外部下载受保护歌曲，不能通过转录、音色合成、MIDI或其他工具重构它。用户提供录屏时只剪该文件里实际存在的音频，不能拼补缺失歌曲。音乐、音效、图片、字体和生成平台权利要分别登记（有无公开/商用/再分发权）；发布账号权限不等于素材授权。

## 声音工程 

把 VO、BGM、SFX 分开；审片/混音保留原始音轨。如果用户明确「动作音效不要变」，仅调整/替换 BGM 并混音，不对整条已混音轨做全局降噪/均衡/整体限幅而改变 SFX 或 VO。保留原 BGM 版本，同时按用户需求输出「仅口播+动作SFX」对照。原声层嵌入视频但无分轨时，先说明分离难点，不能保证完美还原。

建议：先清楚听懂旁白，不削波；音乐低于旁白约15–22dB只是起点，按口播和实际内容调。BGM轻淡、与内容氛围一致、在说话处适度duck；片头/尾淡入淡出。音效只在重要转场、操作、证据高亮时有意义；短 click、whoosh、键盘等可以独立 cue sheet，勿每个元素都配一声。第三方音效 skill 先审许可证、运行与外部依赖，不因“开源”就允许附带未授权音乐。

### 录屏音频提取与切边

如果用户已提供录屏，测流信息、波形、听感与重复段；完全核实首尾后再 trim。原视频与原取样保留。下列示例仅作操作方式，必须替换为实际时间：

```bash
ffprobe -v error -show_streams -show_format -of json provided-recording.mp4
ffmpeg -v warning -i provided-recording.mp4 -vn -c:a pcm_s16le raw.wav
ffmpeg -hide_banner -i raw.wav -af silencedetect=n=-40dB:d=0.4 -f null -
ffmpeg -ss 1.50 -i raw.wav -t 8.00 -af "afade=t=in:d=0.05,afade=t=out:st=7.8:d=0.2" -c:a pcm_s16le edited.wav
```

silencedetect 仅提示候选静音，不代表重复（具体听与比对波形）；不可因阈值错误而切掉有语义的停顿。需要循环配乐时，仅循环授权的原始片段，以自然衔接与交叉淡入淡出作剪辑；不延补原作品未提供的乐句。

### 混音

例如已经有原始 narration+SFX、用户提供授权 BGM两轨，一次性转码混合成 AAC：
```bash
ffmpeg -i picture.mp4 -i narration-sfx.wav -i authorized-bgm.wav \
  -filter_complex "[2:a]volume=-18dB,afade=t=in:d=0.15[bg];[1:a][bg]amix=inputs=2:duration=first:normalize=0[a]" \
  -map 0:v:0 -map "[a]" -c:v copy -c:a aac -b:a 192k -movflags +faststart output.mp4
```
先核对 FFmpeg 版本是否支持具体滤镜参数，检查两轨时长、起始 pts/sample rate，确定 BGM 足够长。可对 BGM 单轨做重复和淡出；不准无声代替、不授意下载歌。归一化设置故意不让混音器把旁白/音效自动整体降一半，但有削波风险；重新调 BGM 水平，用峰值、响度、试听确认。若需要 limiter，明确它的影响、优先处理较响素材而非原 SFX。

## 字幕同步

优先从最新配音稿匹配实际合成/录制音频。每次台词修改、片头换长、暂停删除均重新验证 timecodes。保存易编辑 SRT 和成片内烧录字幕（按用户需求）。别将文字完整但不同步当合格：抽检术语、数字、否定词、换句点、语速；逐段检查英文与中日韩字符换行。原口播术语的发音、噪音和语义应实际试听。

### 输出规格及压缩

```bash
ffmpeg -i master-source.mp4 -c:v libx264 -pix_fmt yuv420p -crf 18 -preset medium -c:a aac -b:a 192k -movflags +faststart master.mp4
ffmpeg -i master.mp4 -vf 'scale=1280:-2' -c:v libx264 -crf 25 -c:a aac -b:a 96k -movflags +faststart mobile-review.mp4
python scripts/media_qc.py master.mp4 --width 1920 --height 1080 --fps 30 --srt subtitles.srt
```

示例假定用户确认源画幅已正确，不把比例转换仅当缩放；master 的清晰度和后期素材分辨率不能靠提高码率凭空增加。先做高清视频，手机预览独立命名。若消息渠道有限额且高清不能发送，发送可访问授权的精简 MP4 和可打开的完整资料，不声称高清件已成功发送。必要时用目标体积算平均视频码率：(目标字节×8÷秒数)−音频码率再留封装余量；实际验证输出大小。

## 验收

跑完整解码（不是仅探测 metadata）、总帧数/时长/画幅/帧率、声音完整、有无削波；查切换点前后帧有无重复漏掉和音画错位，SRT时轴对齐。必要时做手机试听。只有人声、画面、知识点、字幕、授权、设备均核验通过才说“审片完成”，媒体探测不能替代听感和画面审核。
