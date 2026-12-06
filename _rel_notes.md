## 字幕包 v1.0.0

5,056 条逐句中英双语字幕，SRT 格式，**不含音频**。

| 项目 | 数值 |
|---|---|
| 字幕文件 | 5,056 个 `.srt` |
| 字幕条数 | 33,397 条（英文原文 + 简体中文，无空译） |
| 电台 | 30 个 |
| 体积 | 3.6 MB |
| 编码 | UTF-8（带 BOM） |

### 目录结构

与音频包完全一致，解压到 `Radio_library_CHS_viewer.html` 同目录即可被播放器识别：

```
music/                      1,639 个 .srt，平铺
blocks/                     20 个电台文件夹，3,417 个 .srt
```

文件名与对应音频同名，例如：

```
music/1a0e21000_00000000_Honey FM · talk_night.ogg
music/1a0e21000_00000000_Honey FM · talk_night.srt
```

### 用法

- 单独看字幕：解压后直接用 PotPlayer / VLC / 剪映 打开任意 `.srt`
- 配合音频：把 `.srt` 与同名音频放一起，播放器会自动加载；或用本项目页面（`开始播放.bat`）边听边看、点句跳播
- 只有字幕、没有音频时，页面仍可浏览、搜索、导出

### 校验

```
SHA256  4cf789f08bb92e2ac73c66f9ae56a0b112c794baae7c333ae4ee6e8a2d636a8e
```

### 说明

字幕由 ASR + 人工校对整理（标注 `radio_remaining_reviewed` 等质量级别），可能存在错漏。台词版权归 Rockstar Games / Take-Two，本包仅收录自制的转录与翻译，供语言学习与研究使用。
