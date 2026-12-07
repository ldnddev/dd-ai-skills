// Typed access to shots.json (edit per video) and cues.json (written by scripts/make_captions.py).
import shotsJson from './shots.json';
import cuesJson from './cues.json';

export type Theme = {bg: string; border: string; text: string; muted: string; accent: string; capOn: string; capOff: string; outline: string};
export type Shot =
  | {start: number; kind: 'phones'; srcs: string[]; w?: number; h?: number; push?: number}
  | {start: number; kind: 'image'; src: string; w: number; h: number; top: number; border?: boolean; push?: number}
  | {start: number; kind: 'text'; lines: string[]}
  | {start: number; kind: 'brand'; icon?: string; title: string; subtitle?: string; cta?: string; note?: string};
export type Spec = {fps: number; width: number; height: number; total: number; crossfade: number; endFade: number;
  audio: string; fonts: {mono: string; sans: string}; theme: Theme; shots: Shot[];
  /** 'outline' (default, dark themes) or 'bar' (solid dark bar behind captions, for light app themes). */
  captions?: {style?: 'outline' | 'bar'; bar?: string}};
export type Word = {w: string; s: number; e: number};
export type Cue = {start: number; end: number; lines: Word[][]};

export const spec = shotsJson as unknown as Spec;
export const cues = cuesJson as unknown as Cue[];
