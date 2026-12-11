/** 共用件：配色换算、开源字体加载、左上角活动角标 */
import React from 'react';
import { staticFile } from 'remotion';
import { SAFE, type ThemeTokens } from './model';

const abs = (x: number, y: number): React.CSSProperties => ({
  position: 'absolute',
  left: x,
  top: y,
});


export const hexToRgba = (hex: string, alpha: number): string => {
  const clean = hex.replace('#', '');
  if (clean.length !== 6) return `rgba(14,22,36,${alpha})`;
  const r = parseInt(clean.slice(0, 2), 16);
  const g = parseInt(clean.slice(2, 4), 16);
  const b = parseInt(clean.slice(4, 6), 16);
  if ([r, g, b].some(Number.isNaN)) return `rgba(14,22,36,${alpha})`;
  return `rgba(${r},${g},${b},${alpha})`;
};

export const FONT_DISPLAY = '"NavyDisplay","NavyBold","PingFang SC",sans-serif';
export const FONT_BOLD = '"NavyBold","PingFang SC","Microsoft YaHei",sans-serif';

export const displayStyle = (
  size: number,
  color: string,
  ls = 0,
): React.CSSProperties => ({
  fontFamily: FONT_DISPLAY,
  fontWeight: 400,
  fontSize: size,
  lineHeight: 1,
  color,
  letterSpacing: ls,
  whiteSpace: 'nowrap',
});

export const boldStyle = (
  size: number,
  color: string,
  ls = 0,
): React.CSSProperties => ({
  fontFamily: FONT_BOLD,
  fontWeight: 700,
  fontSize: size,
  lineHeight: 1.05,
  color,
  letterSpacing: ls,
  whiteSpace: 'nowrap',
});

let fontPromise: Promise<unknown> | null = null;
export const loadFonts = (): Promise<unknown> => {
  if (fontPromise) return fontPromise;
  fontPromise = (async () => {
    const defs: [string, string, string][] = [
      ['NavyDisplay', 'fonts/smiley.otf', '400'],
      ['NavyBold', 'fonts/bold.otf', '700'],
      ['NavyBold', 'fonts/bold.otf', '400'],
    ];
    await Promise.all(
      defs.map(async ([fam, rel, wt]) => {
        try {
          const ff = new FontFace(fam, `url(${staticFile(rel)})`, {
            weight: wt,
            display: 'block',
          });
          const loaded = await ff.load();
          document.fonts.add(loaded);
        } catch {
          // 回退到样式声明中的 CSS @font-face 或系统字体
        }
      }),
    );
    await Promise.all([
      document.fonts.load('400 100px "NavyDisplay"', '0123456789稳').catch(() => []),
      document.fonts.load('700 48px "NavyBold"', '组局复盘重点步骤').catch(() => []),
    ]);
  })();
  return fontPromise;
};

export const FontStyleTag: React.FC = () => (
  <style>{`
@font-face {
  font-family: "NavyDisplay";
  src: url("${staticFile('fonts/smiley.otf')}") format("opentype");
  font-weight: 400;
  font-style: normal;
  font-display: block;
}
@font-face {
  font-family: "NavyBold";
  src: url("${staticFile('fonts/bold.otf')}") format("opentype");
  font-weight: 100 900;
  font-style: normal;
  font-display: block;
}
  `}</style>
);

export const EventBadge: React.FC<{
  text: string;
  T: ThemeTokens;
}> = ({ text, T }) => {
  const fs = text.length > 15 ? 24 : text.length > 12 ? 26 : 28;
  return (
    <div
      style={{
        ...abs(114, 258),
        maxWidth: SAFE.x1 - 114,
        height: 56,
        boxSizing: 'border-box',
        display: 'inline-flex',
        alignItems: 'center',
        gap: 10,
        padding: '0 22px',
        background: hexToRgba(T.bg, 0.88),
        border: '1.5px solid rgba(255,255,255,0.22)',
        borderLeft: `5px solid ${T.accent}`,
        borderRadius: 8,
        boxShadow: '0 8px 20px rgba(0,0,0,0.38)',
        overflow: 'hidden',
      }}
    >
      <span
        style={{
          ...boldStyle(fs, T.text, 1.5),
          overflow: 'hidden',
          textOverflow: 'ellipsis',
        }}
      >
        {text}
      </span>
    </div>
  );
};
