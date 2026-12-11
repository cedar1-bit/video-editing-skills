# 现场 vlog 快剪（live-vlog-cut）

不用录口播：把一场活动的现场花絮视频、照片和一首配乐，跟着节拍剪成 20–40 秒的竖屏 vlog（1080×1920，30fps）。适合把线下聚会、活动、展会、探店的现场镜头剪成发抖音、视频号、小红书的短视频，不用出镜讲话。

有人出镜讲口播的片子，用配套 Skill「口播 B-roll 剪辑」（koubo-broll-edit）。

---

## 核心特性

- **不用选风格，素材给齐就开工**：成片结构固定为开头四图拼贴 → 实拍大卡配两行关键词 → 横条小结 → 合影收尾，AI 只需要挑镜头、写关键词。
- **自动测节拍、跟鼓点换画面**：纯 Python 测配乐拍速和第一拍，砸卡、关键词、横条全部卡在拍点上；慢歌自动按半拍换画面。也可以手写拍速。
- **自动配音效**：砸卡、升起、横条、片尾各配一种 CC0 音效，配乐和音效一起定标到约 -16 LUFS。
- **两套配色**：默认翡翠绿（深绿 #007062 配金黄），可换深蓝橙。
- **三道自动体检**：文字和框逐帧不出抖音安全区、没有黑帧和亮度突变、没有 4 秒以上的静止画面；体检不过不出片。
- **隐私打码**：素材上写打码框，先打码再裁切。
- **读写有边界**：只读你指定的素材文件夹（不跟随软链接）；产物只写进 `outputs/` 下本次的目录，中间文件先写进本次独占的临时文件夹再换上，已有旧结果时默认停下，你确认后才替换。

## 快速开始

确保本机已安装 **Node.js 18+**、**Python 3.9+**、**FFmpeg** 与 **Google Chrome**：

```bash
npm install
pip install -r requirements.txt   # Pillow 版本已写死，从 PyPI 官方源安装
python3 scripts/fetch_fonts.py   # 从官方开源仓库下载字体并核对 SHA-256
python3 scripts/doctor.py        # 全部 [OK] 即可

# 跑内置演示片（素材全部由代码画出来）
python3 scripts/make_demo.py
npm run cli -- build --project examples/demo/project.json --out outputs/demo --name demo-v1.mp4
```

剪自己的素材时，把花絮、照片和配乐都放进同一个文件夹（不在这个文件夹里的文件不会被读取），对 AI 说：「读取 live-vlog-cut 的 SKILL.md，把这个文件夹里的现场花絮剪成一条 vlog」。AI 会先出素材总览和镜头表给你确认，再出 10 秒小样，你点头后出全片。

> **实测范围**：macOS 已实测；Windows 暂未测试。详细装法和排错见 [环境安装与排错指南](references/setup-guide.md)。

## 目录结构

| 路径 | 用途 |
|---|---|
| `SKILL.md` | AI 执行的总指令 |
| `src/` | Remotion 渲染引擎与 `cli.ts` 命令行 |
| `scripts/` | 素材总览 `peek.py`、预处理与测节拍 `prepare.py`、体检 `verify.py`、混音 `audio_mix.py`、环境自检 `doctor.py`、字体下载 `fetch_fonts.py`、演示素材 `make_demo.py`、读写边界 `safe_io.py` |
| `tests/` | 读写边界的负向测试（越界路径、软链接、覆盖旧结果）：`python3 tests/test_safe_io.py` |
| `assets/fonts/` | 字体许可与来源说明（字体文件由 `fetch_fonts.py` 下载） |
| `assets/sfx/` | 5 条 CC0 音效及授权清单 |
| `references/` | [字段说明](references/schema-guide.md)、[安装排错](references/setup-guide.md) |
| `examples/` | `demo/` 演示工程、`template/` 可照抄的工程模板 |

## 许可说明

- 代码与模板：**MIT License**（见 [LICENSE](LICENSE)）。
- 字体：**SIL Open Font License 1.1**（见 [assets/fonts/LICENSE.txt](assets/fonts/LICENSE.txt)，来源和校验值见 [assets/fonts/SOURCES.md](assets/fonts/SOURCES.md)）。
- 音效：**CC0 1.0**（见 [assets/sfx/LICENSE.md](assets/sfx/LICENSE.md)）。
- 渲染引擎 Remotion（npm 固定版本 4.0.521）：个人和 3 人以内的公司可免费使用（含商用），更大的营利组织需向 Remotion 购买公司授权，条款见安装后的 `node_modules/remotion/LICENSE.md`。
- 配乐需用户自备合规曲目，本包不捆绑音乐。

## 本版审核材料

关键脚本、固定依赖、联网与读写说明及验证结果见 [AUDIT.md](AUDIT.md)。
