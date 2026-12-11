# Video Editing Skills（个人短视频剪辑技能集）

一套去平台化、无埋点、本地可复现的 Agent 视频剪辑技能包，覆盖从**口播去口误**、**口播配花絮成片**到**无口播现场卡点快剪**的完整短视频生产链路。

## 包含技能

| 序号 | 技能目录 | 定位与适用场景 | 推荐组合 |
|---|---|---|---|
| ① | [`skills/koubo-cut`](skills/koubo-cut/SKILL.md) | **剪气口（有口播）**：火山引擎字级转录 + AI 标记重复重说/口癖/长停顿 + 本地审核页确认，导出剪映主轨草稿 / FCPXML / MP4 / SRT 与 A 模式剪辑正本 | 有口播第一步 |
| ② | [`skills/koubo-broll-edit`](skills/koubo-broll-edit/SKILL.md) | **口播配花絮出片（有口播）**：将剪好气口的口播（搭配 `.srt` 或 `cut_words.json`）包装成竖屏 1080×1920 成片（实拍卡片、右下圈人像、大数字标题、满屏页签与带走纸卡），带安全区/黑帧/静止帧/响度自动体检 | 接在 ① 之后 |
| ③ | [`skills/live-vlog-cut`](skills/live-vlog-cut/SKILL.md) | **无口播花絮卡点（不露脸出片）**：现场花絮视频 + 照片 + 一首配乐，踩拍剪成 20–40 秒竖屏 vlog（1080×1920，30fps），带安全区/黑帧/静止帧/响度自动体检 | 无口播独立出片 |

## 组合工作流

- **有口播出片链路**：原始口播 → `koubo-cut`（去口误/气口，导出精剪视频与字幕）→ `koubo-broll-edit`（配花絮/卡片/动效与自动体检出片）
- **无口播快剪链路**：现场视频/照片 + BGM → `live-vlog-cut`（节拍识别 + 卡点快剪与自动体检出片）

## 快速安装

### 方式一：Git 克隆 + 一键挂载（推荐）

```bash
git clone https://github.com/cedar1-bit/video-editing-skills.git
cd video-editing-skills
bash scripts/install-local.sh
```

脚本会自动将三个技能软链到本机已存在的 Agent 技能目录（`~/.agents/skills`、`~/.claude/skills`、`~/.codex/skills`、`~/.gemini/config/skills`）。

### 方式二：直接下载压缩包（适合手动放入技能目录）

前往本仓库 [Releases v1.0.0](https://github.com/cedar1-bit/video-editing-skills/releases/tag/v1.0.0) 按需下载：
- `koubo-cut.zip`（Skill ① 剪气口）
- `koubo-broll-edit.zip`（Skill ② 口播配花絮出片）
- `live-vlog-cut.zip`（Skill ③ 无口播花絮卡点快剪）
- `video-editing-skills-all.zip`（三合一完整打包）

解压后把技能文件夹放进你使用的 Agent 客户端的 `skills/` 目录即可。

## 各技能首次运行准备

- **`koubo-cut`**：需配置环境变量 `VOLCENGINE_API_KEY`（详见 [`skills/koubo-cut/README.md`](skills/koubo-cut/README.md)）。
- **`koubo-broll-edit` / `live-vlog-cut`**：因开源字体体积较大未提交到仓库，首次使用前在对应技能目录下运行：
  ```bash
  npm install
  python3 -m pip install -r requirements.txt
  python3 scripts/fetch_fonts.py
  python3 scripts/doctor.py
  ```

## 许可说明

各子目录独立保留对应的上游开源许可证（`koubo-cut` 遵循 `AGPL-3.0`，`koubo-broll-edit` 与 `live-vlog-cut` 遵循 `MIT`，开源字体遵循 `SIL OFL 1.1`，内置音效遵循 `CC0 1.0`），详见各目录内 `LICENSE` 文件。
