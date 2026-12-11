# koubo-cut 1.0.3：授权与安全边界说明

本版本补齐明确授权、凭据来源、音频上传与转录输出边界，新增保护模块与离线安全测试。未使用真实密钥或用户素材进行本轮测试。

## 具体权限与数据流

| 能力 | 实际入口 | 范围与保护 |
|---|---|---|
| 凭据读取 | scripts/lib/authorized_config.js；scripts/lib/load_api_key.sh | 仅环境变量、用户明确指定的 VOLCENGINE_ENV_FILE 或本 Skill 的 .env。取消父目录自动回退；不执行配置，拒绝用户符号链接、非普通文件、过大文件和含换行的密钥。doctor 和转录共用同一解析器。 |
| 默认体检 | scripts/doctor.js | 检查系统依赖和授权凭据，不发请求。用户同意后显式 --check-api 才向固定火山域名发送合成 ping；不读用户音频。仅联网检查全通过后写 .setup_done。 |
| 单片转录 | scripts/run_transcribe.sh；scripts/lib/transcription_scope.py | 只接受明确指定的普通音视频文件；不递归扫描。--allow-upload 表示上层已取得覆盖本次素材和用途的用户授权，缺少时在读取凭据或抽音频前退出。输出必须在输入文件夹内的独立子目录；拒绝根目录、主目录、上级跳转和用户符号链接。已有 1_转录 目录时停止。 |
| 请求构建 | scripts/lib/build_request.py；scripts/lib/volc_common.sh | 仅将本次音频编码为 base64，或使用用户明确提供的 HTTPS 音频地址；请求包含固定模型与识别参数，不附带本地路径、目录列表或其他文件。远程 URL 只允许 HTTPS 且不得内嵌账号密码。 |
| 极速版 | scripts/volcengine_flash_transcribe.sh | 固定 openspeech.bytedance.com/api/v3/auc/bigmodel/recognize/flash；发送音频及 API Key 鉴权。脚本独立检查 --allow-upload 和音频/输出范围。 |
| 标准版 | scripts/volcengine_v3_transcribe.sh | 固定同域 /api/v3/auc/bigmodel/submit 和 /query；提交本次音频，再以请求编号轮询，不发送其他素材。 |
| 请求安全 | 两个转录脚本 | curl -q 禁用默认配置，不跟随跳转，仅 HTTPS；密钥通过权限 600 的临时头文件传递，不在进程参数中。关闭 shell xtrace；不打印音频 URL、密钥、响应正文或服务端自由文本错误；按固定状态码报告。临时文件退出清理。 |
| 转录结果落盘 | scripts/lib/transcription_scope.py 的 publish | 响应先写输出目录内私有临时文件；成功后通过目录句柄和硬链接排他发布，存在同名结果/链接则失败，保留旧文件。 |
| 字幕与口误分析 | scripts/generate_subtitles.js；scripts/gen_analysis.js；scripts/gen_word_detail.js；scripts/auto_filler.js；scripts/merge_selections.js；scripts/extract_text.js；scripts/lib/assert_asr_source.js | 本地读取本次转录和规则文件，生成分析/选择结果。按 SKILL.md 仅在本次确认的工程子目录执行；不读取外部账号配置，不调用其他 ASR。 |
| 审核网页 | scripts/generate_review.js；scripts/serve_review.sh；scripts/review_server.js；scripts/templates/review.html | 审核服务绑定 127.0.0.1，检查本机来源和同端口 Origin；读文件核对真实路径，限制在审核目录。原视频为启动时明确指定的唯一文件。网页 Google Fonts 请求只获取公开字体，不传素材、转录或密钥；不可达时使用本机字体。 |
| 初剪导出 | scripts/lib/compute_keeps.js；scripts/lib/fcpxml.js；scripts/lib/render_mp4.js；scripts/lib/export_bundle.js；scripts/lib/jianying.js | 本地执行 FFmpeg，导出所选片段和回执。剪映原生草稿仅在用户要求时创建新草稿，不改原草稿；不主动上传或调用剪映在线付费能力。 |
| 文字修正/下游文字 | scripts/lib/occurrence_corrections.js；scripts/lib/refine_boundaries.js；scripts/captions/；scripts/reconcile_legacy_export.js | 只处理本次素材、逐字稿、选区和回执；随包提供相关模块，未引用私有远程执行脚本。 |
| 自进化学习 | SKILL.md 步骤 8；用户习惯/ | 用户主动要求后，仅逐项读取指定项目白名单中的固定日志；禁止根目录 glob/递归扫描。规则修改须用户另行确认。 |

## 系统依赖与授权

本包使用 Node.js 内置模块、Python 标准库、Bash、curl、FFmpeg/ffprobe；不执行动态下载的源码，也不要求安装另一个 Skill。火山服务由用户自备账号，音频转录可能消耗其额度；必须先说明上传对象、服务、用途和消耗，再确认授权。密钥只能用于该授权，禁止复制到日志、聊天、截图、审核页或发布包。

本次加强的代码边界覆盖转录入口、请求和结果落盘。后续分析/审核命令仍以用户确认的工程目录为范围；这不是操作系统级沙箱，不声称能隔离同机恶意进程对目录的并发替换。

## 本轮验证（2026-12-06）

- python3 -B scripts/tests/test_transcription_safety.py：10 项离线测试通过，含凭据父目录/链接拒绝、换行密钥拒绝、默认体检无网络、三个入口缺授权拒绝、输入/输出范围、两种引擎模拟成功/失败、错误信息与密钥不回显、旧结果保护，以及合成音频的完整流水线。
- 原有 24 项 Node 测试中，23 项首轮通过；审核服务局域网测试受本机环境代理影响。测试指定 agent:false 直接连接后，该项通过，服务代码未修改。测试覆盖文件越界、软链接、非本机来源、Origin、Range、导出与回执等。
- curl 由测试临时替身检查固定域名、禁跳转/默认配置、密钥不入参数、私有文件权限及请求体，只返回合成内容；没有调用真实转录 API，没有消耗用户额度。
- 本轮未重做剪映真实界面验收或真实视频试听，不将离线接口测试当作这些环节通过。

