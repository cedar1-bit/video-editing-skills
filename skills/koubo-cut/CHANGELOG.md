# 更新日志

以下记录 `koubo-cut` 各版本的功能演进与安全边界修复。

## v1.0.3 · 2026-12-06

- 收紧密钥来源与音频上传授权，增加转录路径隔离和旧结果保护，默认离线体检，补充安全边界说明与离线安全测试。
- 转录请求关闭默认 curl 配置与跳转，密钥及错误正文不回显；只读明确授权配置，不读取父目录。转录范围、输出排他发布和上传确认由脚本执行；浏览器审核保持原功能。
- 修复本机代理影响局域网拦截测试的问题，测试使用直接连接；详见 AUDIT.md。

## v1.0.2 · 2026-11-30

### 安全修复（第二轮）

- **路径里的特殊符号不再被当成命令执行**：`scripts/serve_review.sh` 生成启动脚本时，路径用 `printf %q` 转义，端口只收数字；`scripts/generate_review.js`、`scripts/lib/refine_boundaries.js` 调 ffmpeg/ffprobe 改用参数数组（`execFileSync` / `spawnSync`），不经 shell。文件夹或文件名里有 `$()`、反引号、引号时只当普通字符，名字带引号时静音检测也不再悄悄失败。`refine_boundaries.js` 另导出 `decodeEnvelope` 供测试使用。
- **API Key 不进命令行参数**：`scripts/volcengine_flash_transcribe.sh`、`scripts/volcengine_v3_transcribe.sh` 把 Key 写进权限 600 的临时文件，用 `curl -H @文件` 传；临时文件名改成结尾 `XXXXXX`（macOS 自带 `mktemp` 原写法文件名固定，并发或残留时会失败）。
- **审核服务只认自己的页面**（`scripts/review_server.js`）：Origin 只接受审核页同端口的地址，去掉 `Access-Control-Allow-Origin: *`；Range 请求先校验，格式错误或越界回 416，不再让服务进程崩溃。
- **FCPXML 文件名转义**（`scripts/lib/fcpxml.js`）：文件名写进 XML 属性前转义 `& < > " '`，名字带这些符号时工程文件仍合法。
- **SKILL.md**：视频路径示例改用单引号。
- **新增测试**：`scripts/tests/path_injection.test.js`（怪路径不执行命令、FCPXML 转义），`review_server_security.test.js` 补跨端口 Origin、CORS 头和非法 Range。全部 24 项通过，新增检查在修复前的代码上全部失败。

## v1.0.1 · 2026-11-30

### 安全修复

- **审核服务只给本机用**（`scripts/review_server.js`）：服务只绑定 `127.0.0.1`，所有请求都要通过本机来源校验（TCP 来源地址、Host、Origin），局域网里的其他设备连不上，也挡住 DNS 重绑定。启动地址、`serve_review.sh` 和提示文字同步改成 `http://127.0.0.1:端口`。
- **读文件不越界**：`/api/download/` 只放行审核目录（`3_审核/`）里的 MP4、FCPXML、SRT；静态文件只读审核目录。两处都先规范化路径，再按真实路径（解开软链接）核对边界，越界一律 404。
- **新增负向测试**（`scripts/tests/review_server_security.test.js`）：目录外绝对路径、`../` 越界、编码后的 `../`、软链接逃逸、非导出产物、非本机 Host 和 Origin、从局域网地址连接。

## v1.0.0 · 2026-10-15

### 新增

- **剪映主轨草稿导出**（`scripts/lib/jianying.js`、`jianying_template.json`，`POST /api/jianying`）：用和 FCPXML 同一组保留段、帧率和句尾检查，生成一份全新的剪映原生草稿，视频在主轨。原因：剪映 11.3.0 导入 FCPXML（即使写了 lane=0）画面仍落在附加轨。每次导出新建草稿，不改已有草稿；默认 macOS 草稿目录，可用 `JIANYING_DRAFT_ROOT` 指定。
- **MP4 导出**（`scripts/lib/render_mp4.js`，`POST /api/mp4`）：按同一组保留段分段编码后拼接，中间音频用 PCM，避免每个切点重复引入 AAC 延迟。
- **SRT 导出**（审核页「导出 SRT」）：时间码对应剪后视频，带上审核页里改过的字。
- **成套导出与回执**（`scripts/lib/export_bundle.js`）：FCPXML、`review_log.json`、`rough-cut-export.receipt.json` 一起写，回执最后写并用 SHA-256 绑定前两者和逐字稿；任一文件写失败或被单独替换，API 不返回成功。
- **双击改字**（`scripts/lib/occurrence_corrections.js`，`POST /api/corrections`）：三种范围——全局词典、本片词典、只改这一处；改字只改显示和词典，不改转录原文；「只改这一处」的修改最后生效，不会被词典再替换，也不会带回已删除的词。
- **字幕断行预览**（`POST /api/captions-preview`，附带 `scripts/captions/`）：按剪后时间轴出逐句文字，再按确定性中文断行规则（`用户习惯/断行prompt.md`）断行。
- **转录来源守卫**（`scripts/lib/assert_asr_source.js`）：分析和生成审核页之前，要求同目录有火山引擎产物 `volcengine_v3_result.json`，缺了就停；换别的引擎必须由用户确认后写 `1_转录/.asr_override.json`。
- **旧工程补导出**（`scripts/reconcile_legacy_export.js`）：给新版之前导出的工程补齐回执。
- **测试**：`scripts/tests/` 下 6 个文件、20 个用例（句尾保护、成套导出、MP4、剪映草稿、改字 API、改字逻辑）。

### 改进

- **默认「只删标红」的安全模式**（`scripts/lib/compute_keeps.js`、`fcpxml.js`）：删除范围等于红色明确选区，静音数据不参与实际切点；切口碰到未选中的字就阻断导出；FCPXML 边界按源视频真实帧率向外取整（开头 floor、结尾 ceil）。旧的静音吸附行为只在显式兼容模式（`preserveNaturalPauses:false`）里保留。
- **审核页**（`scripts/templates/review.html`）：静音阈值一键勾选、句尾保护面板、字幕预览开关、四个导出按钮；改字覆盖层；播放跳段与导出共用同一份实际切点。
- **审核服务**（`scripts/review_server.js`）：新增上述 API；只接受本机请求。
- **剪辑规则**（`用户习惯/规则.md`）：重说（retake）四步判断、删前保后、短句护栏、语境词四个判据、停顿四类先分类再压缩、陈述句复述成反问不算重说。
- **SKILL.md**：转录引擎硬规则、参考稿存活自检（5.7）、A 模式句尾安全规则、停顿四类与置信分层、交付前四检、剪映主轨交付说明。
- **自检**（`scripts/doctor.js`）：不再在终端打印 API Key 的前几位，只显示长度。

### 没有改

- 转录脚本、口误识别的整体流程（步骤 0–8）、模式 B 转字幕、`用户习惯/经验规则.md`（仍是空模板，从你自己的剪辑里学）。

### 已知限制

- 只在 macOS + 剪映专业版 11.3 上验证过；Windows 未实机测试。
- 剪映主轨草稿只覆盖单条口播视频的帧对齐初剪。
- 剪映首页可能不会立刻显示新草稿，需要退出重开。
