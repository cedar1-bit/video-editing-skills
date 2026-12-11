# 现场 vlog 快剪：能力与安全边界说明

本文档提供本 Skill 的源码导航、读写与联网边界说明以及依赖清单。

## 从工作流到真实代码

| 步骤或能力 | 包内源码与配置 | 读取、写入及联网行为 |
|---|---|---|
| 字体下载 | scripts/fetch_fonts.py；assets/fonts/SOURCES.md | 只从官方开源上游仓库（`atelier-anchor/smiley-sans` `v2.0.0` 与 `notofonts/noto-cjk` `Sans2.004`）固定版本拉取两款字体，预置 SHA-256 校验通过后原子写入 `assets/fonts`；不执行下载内容。字体二进制不随包打包，下载脚本、来源、许可和校验值随包提供。 |
| 环境体检 | scripts/doctor.py；requirements.txt；package.json；package-lock.json | 检查本地 Python、Pillow、Node、FFmpeg、浏览器、字体和音效；只执行版本检查，不自行安装依赖，不读取密钥，不上传素材。 |
| 素材总览 | scripts/peek.py；scripts/common.py；scripts/safe_io.py | 用户明确指定一个素材目录；iter_material_files 不跟随符号链接，跳过隐藏项；总览先在独占目录生成再发布。 |
| 镜头与音乐准备 | scripts/prepare.py；scripts/common.py；scripts/safe_io.py | material_roots/safe_input 将输入限定在分镜声明的素材目录和分镜所在目录；拒绝范围外路径和用户符号链接。抽帧、节拍分析、复制音乐均本地完成。 |
| 渲染与封装 | src/cli.ts；src/index.tsx；src/Root.tsx；src/LiveCutFilm.tsx；src/model.ts；src/shared.tsx；scripts/chrome-no-clone.sh | 本机 Remotion 与浏览器渲染，FFmpeg 封装。resolveSafeOutDir、assertInsideDir 和 validateSafeFileName 限制输出和资源；固定系统可信路径寻找浏览器、Python、FFmpeg。使用参数数组调用进程，无远程脚本下载执行。 |
| 音频混合 | scripts/audio_mix.py；scripts/safe_io.py；assets/sfx/ | 只读本次工作目录中的素材副本和随包 CC0 音效；生成混音与响度报告，默认拒绝替换旧产物。 |
| 体检 | scripts/verify.py；scripts/common.py；scripts/safe_io.py | 本地读取渲染帧及本次计划，检查安全区、黑帧、静止画面并保存报告。 |
| 示例 | scripts/make_demo.py；examples/demo/project.json；examples/template/project.json | 本地生成明确标注的合成示例；不获取用户相册、不扫描其他项目。 |

## 外部能力和依赖

- 依赖安装由使用者授权：Node 包来源为 npm 官方 registry；版本由 package.json 和 package-lock.json 精确锁定。Python Pillow 由 PyPI 官方源安装，Python 3.9 使用 11.3.0，Python 3.10 及以上使用 12.3.0。
- 系统软件为本机 Node.js 18+、Python 3.9+、FFmpeg/ffprobe 和 Chrome/Edge；包不替用户安装系统服务，不开放远程管理入口。
- 下载字体需要 GitHub 网络；素材剪辑与体检不调用云端模型或转录服务。配乐由用户提供或经用户确认后从许可明确的来源取得。
- 不读取环境密钥、浏览器 Cookie 或账号文件；不把现场视频、照片和配乐发送到字体源或其他外部服务。
- 输出限制在本 Skill 的 outputs 专属子目录；同名旧成果默认拒绝替换，用户明确确认后才可用 --overwrite。中间产物使用私有临时目录，文件发布采用排他创建/原子替换。
- 这两个相互推荐的剪辑 Skill 是不同场景的替代工具，不是必装依赖；本版 Skill 依赖清单为空。

## 验证记录

- `python3 -B -m unittest discover -s tests -p test_safe_io.py`：16 项通过，覆盖输入越界、软链接防护、输出越界与旧成果保护。
- 关键脚本、源码、依赖锁和引用文档均随包提供，无外置未随包的私有执行脚本。

