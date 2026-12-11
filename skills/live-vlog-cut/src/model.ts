/** 现场 vlog 快剪：安全区、配色令牌、缓动函数与分镜计划类型 */

/** 竖屏安全区常量（留出平台上下与右侧按钮区；信息像素严禁越出此框） */
export const SAFE = {
  x0: 110,
  x1: 879,
  y0: 250,
  y1: 1355,
};

export interface ThemeTokens {
  bg: string;
  accent: string;
  paper: string;
  text: string;
  muted: string;
  ink: string;
  inkMuted: string;
  /** 米白纸面上的强调色；亮色强调（金黄）放纸上太浅，单独给一个深色 */
  accentInk: string;
}

/** 翡翠绿：深绿 #007062 配金黄强调，默认配色 */
export const EMERALD_THEME: ThemeTokens = {
  bg: '#007062',
  accent: '#F2C14E',
  paper: '#F3F1E8',
  text: '#FFFFFF',
  muted: '#A8C9BC',
  ink: '#12302A',
  inkMuted: '#5A7369',
  accentInk: '#007062',
};

/** 深蓝橙：深蓝底、暖橙强调 */
export const NAVY_THEME: ThemeTokens = {
  bg: '#0E1624',
  accent: '#FF6A2B',
  paper: '#F4F1EA',
  text: '#FFFFFF',
  muted: '#9AA4B6',
  ink: '#161C28',
  inkMuted: '#566070',
  accentInk: '#FF6A2B',
};

export const DEFAULT_THEME = EMERALD_THEME;

/** 内置配色：project.json 写 "theme": "navy" 即切换；也可写 {"preset": "emerald", "accent": "#..."} 在预设上微调 */
export const THEME_PRESETS: Record<string, ThemeTokens> = {
  emerald: EMERALD_THEME,
  navy: NAVY_THEME,
};

export type ThemeInput =
  | string
  | (Partial<ThemeTokens> & { preset?: string })
  | null
  | undefined;

/** 把 project.json 里的 theme（预设名、覆盖对象或两者组合）解析成完整配色 */
export const resolveTheme = (input: ThemeInput): ThemeTokens => {
  if (!input) return DEFAULT_THEME;
  if (typeof input === 'string') return THEME_PRESETS[input] ?? DEFAULT_THEME;
  const { preset, ...over } = input;
  const base = (preset && THEME_PRESETS[preset]) || DEFAULT_THEME;
  return { ...base, ...over };
};

export interface Plan {
  style?: string;
  fps: number;
  width: number;
  height: number;
  duration_frames: number;
  /** 左上角活动角标文字，空则不显示 */
  badge?: string;
  files: Record<string, string>;
  theme?: ThemeInput;
  lc: LiveCutSpec;
  /** 安全区体检版：只画信息元素，不画素材和背景 */
  x_el?: boolean;
  hold?: [number, number][];
}

/** 一段素材在成片里的出现区间（帧号）和它的逐帧图目录 */
export interface LcMedia {
  id: string;
  /** 抽好的帧数；照片为 1 */
  n: number;
  /** 素材第一帧在成片里的帧号，逐帧图按 f - f0 取 */
  f0: number;
}

export interface LcText {
  /** 两行字：第 1 行白字，第 2 行强调色 */
  lines: string[];
  /** 每行出现的帧号 */
  at: number[];
}

export interface LcSegment {
  type: 'open' | 'card' | 'strips' | 'end';
  f0: number;
  f1: number;
  /** open：拼贴卡片（每张的砸入帧号）；card：轮切的多段素材；strips：横条；end：合影 */
  items: (LcMedia & { at: number; label?: string; no?: string })[];
  text?: LcText;
  title?: LcText;
  cap?: string;
  tag?: string;
  enter?: 'slide' | 'cut' | 'rise';
}

export interface LiveCutSpec {
  bpm: number;
  /** 每一拍的帧号 */
  grid: number[];
  header: string;
  segs: LcSegment[];
}

export const clamp = (t: number): number => Math.min(1, Math.max(0, t));
export const easeOut = (t: number): number => 1 - (1 - clamp(t)) ** 3;
export const easeIn = (t: number): number => clamp(t) ** 3;
export const easeInOut = (t: number): number => {
  const x = clamp(t);
  return x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2;
};
