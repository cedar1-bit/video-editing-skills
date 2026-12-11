# 仅供转录脚本读取授权凭据；不扫描父目录，不执行配置，不回显内容。
set +x
API_KEY="$(node "$SCRIPT_DIR/lib/authorized_config.js")" || exit 1
