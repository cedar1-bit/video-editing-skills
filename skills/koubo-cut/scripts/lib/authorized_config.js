'use strict';
// 只读用户明确提供的环境变量、指定文件或本 Skill 的 .env；从不执行配置内容。
const fs = require('fs');
const path = require('path');
const PLACEHOLDERS = new Set(['your_api_key_here', 'your-api-key', 'xxx', '<your_api_key>', '']);
function validKey(value) {
  return typeof value === 'string' && /^[\x21-\x7e]{1,512}$/.test(value)
    && !PLACEHOLDERS.has(value.toLowerCase());
}
function readFileKey(file) {
  const absolute = path.resolve(file);
  let part = path.parse(absolute).root;
  for (const name of absolute.slice(part.length).split(path.sep)) {
    part = path.join(part, name);
    // macOS 系统目录别名不作为用户配置链接；用户创建的链接一律拒绝。
    if (fs.lstatSync(part).isSymbolicLink()
      && !(['/tmp', '/var', '/etc'].includes(part) && fs.realpathSync(part) === '/private' + part)) {
      throw new Error('凭据文件路径含符号链接');
    }
  }
  const fd = fs.openSync(absolute, fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW || 0));
  try {
    const st = fs.fstatSync(fd);
    if (!st.isFile() || st.size > 65536) throw new Error('凭据文件无效');
    let key = '';
    for (const line of fs.readFileSync(fd, 'utf8').split(/\r?\n/)) {
      const m = line.match(/^\s*VOLCENGINE_API_KEY\s*=\s*(.*?)\s*$/);
      if (!m) continue;
      key = m[1];
      if ((key.startsWith('"') && key.endsWith('"')) || (key.startsWith("'") && key.endsWith("'"))) key = key.slice(1, -1);
    }
    return key;
  } finally { fs.closeSync(fd); }
}
function readKey(skillDir, env = process.env) {
  if (env.VOLCENGINE_API_KEY) {
    return validKey(env.VOLCENGINE_API_KEY)
      ? { state: 'ok', key: env.VOLCENGINE_API_KEY, source: '环境变量' }
      : { state: 'invalid_key' };
  }
  const file = env.VOLCENGINE_ENV_FILE || path.join(skillDir, '.env');
  try {
    const key = readFileKey(file);
    return validKey(key) ? { state: 'ok', key, source: '授权配置文件' } : { state: 'invalid_key' };
  } catch (_) { return { state: 'missing_file' }; }
}
module.exports = { readKey, validKey };
if (require.main === module) {
  const result = readKey(path.resolve(__dirname, '../..'));
  if (result.state !== 'ok') {
    console.error('未找到有效的授权 API Key；请在本 Skill 的 .env 或明确指定的配置中设置。');
    process.exit(1);
  }
  // 仅供 load_api_key.sh 的命令替换捕获，禁止直接在会话终端调用本模块。
  process.stdout.write(result.key);
}

