# 字体来源与校验

下面两款 SIL OFL 1.1 开源字体二进制不随包附带，运行 `python3 scripts/fetch_fonts.py` 会直接从官方开源上游仓库的固定版本下载，并核对下表的 SHA-256。

| 文件 | 字体 | 字体内版本号 | 原作者与官方来源 | 许可 |
| --- | --- | --- | --- | --- |
| `SmileySans-Oblique.otf` | 得意黑 Smiley Sans Oblique | 2.000 | atelier-anchor，https://github.com/atelier-anchor/smiley-sans | SIL OFL 1.1 |
| `NotoSansCJKsc-Bold.otf` | 思源黑体 Noto Sans CJK SC Bold | 2.004 | Adobe 与 Google，https://github.com/notofonts/noto-cjk | SIL OFL 1.1 |

## 官方固定版本下载地址

- `SmileySans-Oblique.otf`（`v2.0.0` 发布归档内提取）：https://github.com/atelier-anchor/smiley-sans/releases/download/v2.0.0/smiley-sans-v2.0.0.zip
- `NotoSansCJKsc-Bold.otf`（`Sans2.004` 标签直链）：https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Bold.otf

## SHA-256

```
139b5dcbe70d6d52de85a62d148784c6af4bd161e38fdb62ba0c1e7e5065fca6  SmileySans-Oblique.otf
b5f0d1a190a7f9b43c310a8850630af12553df32c4c050543f9059732d9b4c0a  NotoSansCJKsc-Bold.otf
```

手动从官方仓库下载两个 `.otf` 放入 `assets/fonts/` 后，再运行一次 `python3 scripts/fetch_fonts.py`，校验通过才算装好。许可全文见同目录 `LICENSE.txt`。
