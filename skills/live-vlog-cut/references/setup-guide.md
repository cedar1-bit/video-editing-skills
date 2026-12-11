# 环境安装与排错指南（macOS 已实测 / Windows 未测试）

> **实测范围（2026-12-02）**：macOS 上跑通内置演示片和一条真实聚会素材的 22 秒成片，体检 0 违规。**Windows 暂未测试**，下表的 Windows 装法仅供参考。

## 1. 需要装哪些基础工具

| 工具 | 作用 | macOS 安装 | Windows (PowerShell) 安装（未测试） |
|---|---|---|---|
| **Node.js 18+** | 运行渲染器 | `brew install node` | `winget install OpenJS.NodeJS.LTS` |
| **Python 3.9+** | 预处理、测节拍、体检与混音 | Mac 自带的 `python3` 即可，或 `brew install python` | `winget install Python.Python.3.12`（勾选 Add to PATH） |
| **FFmpeg** | 抽帧、裁切、混音、封装 | `brew install ffmpeg` | `winget install Gyan.FFmpeg` |
| **Google Chrome** | 渲染画面 | 安装 Google Chrome（Mac 上只认 Chrome） | 安装 Chrome 或 Edge |

> 安装完成后请重新打开终端窗口，让环境变量生效。
>
> **素材格式**：照片用 **JPG**（PNG 也行）；视频用 MP4 / MOV。iPhone 的 HEIC 照片只在 Mac 上能自动转换。

## 2. 安装技能包依赖

```bash
cd live-vlog-cut
npm install
pip install -r requirements.txt   # （依赖版本已写死，从 PyPI 官方源安装；Python 3.9 装 Pillow 11.3.0，3.10 及以上装 12.3.0）

# 从官方开源仓库下载 SIL OFL 1.1 字体到 assets/fonts/（固定版本＋SHA-256 校验）
python3 scripts/fetch_fonts.py

python3 scripts/doctor.py
```

> **字体说明**：得意黑和思源黑体 Bold 字体二进制不随包附带，由 `fetch_fonts.py` 直接从官方开源仓库（`atelier-anchor/smiley-sans` `v2.0.0` 与 `notofonts/noto-cjk` `Sans2.004`）固定版本下载并核对 SHA-256（来源见 `assets/fonts/SOURCES.md`）。网络不通时，可到对应官方 Release 页面手动下载两个 `.otf` 放进 `assets/fonts/`，再运行一次脚本校验。

### 各 AI 工具接入方式

- **Claude Code / Codex / Antigravity**：把整个目录放进你的技能目录，对话时说：「读取 live-vlog-cut 的 SKILL.md，把这个文件夹里的现场花絮剪成一条 vlog」。
- **WorkBuddy**：在本目录下开启会话，先让它运行 `python3 scripts/doctor.py`。

## 3. 先跑一遍演示片

```bash
python3 scripts/make_demo.py
npm run cli -- build --project examples/demo/project.json --out outputs/demo --name demo-v1.mp4
```

演示素材全部由代码画出来，约 12 秒；跑完在 `outputs/demo/` 里看 `demo-v1.mp4` 和 `verify.json`（应显示 `"violations": 0`）。

## 4. 常见问题排查

1. **提示找不到 Pillow (`PIL`)**：检查运行 `python3` 和 `pip` 的是不是同一个 Python。macOS 用 Homebrew 时可执行 `/opt/homebrew/bin/python3 -m pip install -r requirements.txt`；也可以在本目录建 `.venv` 再装。脚本只使用系统标准目录或本目录 `.venv` 里的 Python。
2. **提示找不到浏览器**：把 Google Chrome（或 Windows 上的 Edge）装到系统默认位置后重试。
3. **节拍对不上**：预处理会打印测得的拍速和清晰度；清晰度低于 0.5 说明鼓点不明显，在 `music` 里手写 `bpm`（拍/分）和 `beat0`（第一拍在 `src` 之后第几秒）。
4. **提示素材不够长**：这条视频从 `t` 起剩下的时长不够这一段用，会定格在最后一帧；把 `t` 往前调，或换一条更长的素材。
5. **体检报 `still`（连续 4 秒静止）**：一般是一张照片占了太多拍，拆成两张卡或减少拍数。
6. **体检报 `out_of_safe`（文字出安全区）**：关键词太长，缩短到一行 8 个字以内再重跑。
7. **Windows 上 HEIC 照片报错**：先把 `.heic` 批量转成 `.jpg` 再放进素材文件夹。
