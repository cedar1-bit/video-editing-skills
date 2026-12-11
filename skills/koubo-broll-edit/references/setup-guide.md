# 环境安装与排错指南（macOS 已实测 / Windows 未测试）

> **实测范围（2026-11-26）**：macOS 上从零安装、跑通 12 秒演示片和真实口播小样，体检 0 违规；Python 3.9（Mac 自带）和 3.15 都跑通过。**Windows 暂未测试**，下表的 Windows 装法仅供参考，建议现场用 Mac。

## 1. 需要装哪些基础工具

| 工具 | 作用 | macOS 安装 | Windows (PowerShell) 安装（未测试） |
|---|---|---|---|
| **Node.js 18+** | 运行渲染器 | `brew install node` | `winget install OpenJS.NodeJS.LTS` |
| **Python 3.9+** | 预处理、体检与混音 | Mac 自带的 `python3` 即可，或 `brew install python` | `winget install Python.Python.3.12`（勾选 Add to PATH） |
| **FFmpeg** | 音视频处理与字幕烧录 | `brew install ffmpeg` | `winget install Gyan.FFmpeg` |
| **Google Chrome** | Remotion 渲染画面 | 安装 Google Chrome（Mac 上只认 Chrome） | 安装 Chrome |

> 安装完成后请重新打开终端窗口，让环境变量生效。
>
> **素材格式**：现场照片请用 **JPG**（PNG 也行）；花絮视频用 MP4 / MOV。iPhone 的 HEIC 照片只在 Mac 上能自动转换。

---

## 2. 安装技能包依赖

> **开源字体下载说明**：字体文件体积较大未纳入 Git 仓库（`SmileySans-Oblique.otf` 得意黑约 1.91 MiB，`NotoSansCJKsc-Bold.otf` 思源黑体 Bold 约 16.2 MiB）。首次使用请运行 `python3 scripts/fetch_fonts.py` 从官方开源仓库拉取并逐个核对 SHA-256，不一致会删掉并报错（来源、版本和官方手动下载地址见 `assets/fonts/SOURCES.md`）。

```bash
cd koubo-broll-edit
npm install
pip install -r requirements.txt   # （依赖版本已写死，从 PyPI 官方源安装；Python 3.9 装 Pillow 11.3.0，3.10 及以上装 12.3.0）
pip install -r requirements-face.txt   # 可选：跟脸裁竖屏，不装也能出片（OpenCV 固定 4.14.0.94，从 PyPI 官方源安装）

# 从官方开源仓库下载 SIL OFL 1.1 字体到 assets/fonts/ 并校验 SHA-256
python3 scripts/fetch_fonts.py

python3 scripts/doctor.py
```

### 各 AI 工具接入方式

- **Claude Code / Codex / Antigravity**：将本仓库整个目录链接或复制到你的技能目录（如 `~/.agents/skill-library/koubo-broll-edit/`，并在对应客户端 skills 目录建软链），对话时直接说：「读取 `koubo-broll-edit` 的 `SKILL.md`，帮我把这条口播按深蓝橙风格做包装」。
- **WorkBuddy**：把仓库目录放到 WorkBuddy 技能路径或直接在仓库目录下开启会话，先让它运行 `python3 scripts/doctor.py`。

---

## 3. 准备无口误粗剪与 `.srt` 字幕

推荐搭配配套技能 **`koubo-cut`**（需要火山引擎 API Key，有免费额度）：

1. 让 AI 用剪口播处理原始口播：自动标出口误、重复句和长停顿，在审核网页里确认并改对错字。
2. 在审核页分别「导出 MP4」和「导出 SRT」，得到 `cut.mp4` 和 `cut.srt`（字幕时间对应剪后视频）。
3. 把 `cut.mp4`、`cut.srt` 和现场照片（JPG）/花絮视频放进同一个文件夹，就可以让 AI 开始出分镜表和渲染。AI 会先跑 `python3 scripts/peek.py <文件夹>` 认出各个文件、看花絮画面。

> 用其他剪辑软件导出的标准 `.srt` 也能接；没有字幕时，`project.json` 里按秒数写时间点同样能跑。

---

## 4. 常见问题排查

1. **提示找不到 Pillow (`PIL`)**
   - 检查运行 `python3` 和安装 `pip` 的是不是同一个 Python。macOS 如使用 Homebrew，可直接执行：`/opt/homebrew/bin/python3 -m pip install -r requirements.txt`；也可在项目内创建 `.venv` 并用 `.venv/bin/python3 -m pip install -r requirements.txt` 安装。为保证执行安全，脚本只使用系统标准目录或项目内 `.venv` 的 Python。
2. **提示找不到浏览器**
   - 请将 Google Chrome（macOS / Windows）或 Microsoft Edge（Windows）安装到系统默认目录后重试（为保证执行安全，不支持通过环境变量指定任意可执行文件路径）。
3. **体检报 `still`（连续 4 秒静止死画面）**
   - 如果用的是视频素材或满屏人像静止超过 4 秒，在对应位置加一个卡片切换、局部放大或换段；确实需要故意定格的画面，把时间段写进 `project.json` 的 `hold` 字段即可豁免。
4. **体检报 `out_of_safe`（元素越出安全区）**
   - 查看 `verify.json` 里的 `first` 帧号和坐标框，检查是不是在 `CustomOverlay.tsx` 画出了界，或者大标题字数太长超出了右侧 `x=879`；缩短文字或调小字号后重渲即可。
5. **Windows 上 HEIC 照片报错**
   - iPhone 拍的 `.heic` 照片在非 macOS 电脑上请先批量转成 `.jpg` 或 `.png` 再放入素材目录。
