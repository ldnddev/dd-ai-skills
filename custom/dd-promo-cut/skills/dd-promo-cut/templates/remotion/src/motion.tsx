// dd-promo-cut motion kit: flat, eased, no overshoot. Reusable across promos.
// Rules baked in: bezier easing only (no springs with bounce), solid shapes, no blur/glass/transparency effects,
// square or <=4px corners, everything timed in seconds from cues so a new VO only needs a new cues.json.
import React from 'react';
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import type {Cue} from './spec';

export const EASE_OUT = Easing.bezier(0.22, 1, 0.36, 1); // fast start, soft landing, no overshoot
export const EASE_IN_OUT = Easing.bezier(0.65, 0, 0.35, 1);

/** Seconds since the start of the enclosing Sequence. */
export const useT = () => { const f = useCurrentFrame(); const {fps} = useVideoConfig(); return f / fps; };
/** 0..1 progress of [a, a+d] with easing (clamped). */
export const prog = (t: number, a: number, d: number, e = EASE_OUT) =>
  interpolate(t, [a, a + d], [0, 1], {easing: e, extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

// ---------- timing from cues + beat grid ----------
export type Grid = {bpm: number; phase?: number};
/** Snap a time to the beat grid: 'floor' = last beat at or before t, 'round' = nearest. */
export const snap = (t: number, g: Grid, mode: 'floor' | 'round' = 'floor') => {
  const p = 60 / g.bpm, o = g.phase ?? 0, k = (t - o) / p;
  return o + (mode === 'floor' ? Math.floor(k + 1e-6) : Math.round(k)) * p;
};
/** Start time of a word inside cue i (nth occurrence, case/punctuation-insensitive). Falls back to the cue start. */
export const wordAt = (cues: Cue[], i: number, word: string, nth = 0) => {
  const norm = (x: string) => x.toLowerCase().replace(/[^a-z0-9]/g, '');
  const hits = cues[i].lines.flat().filter((w) => norm(w.w) === norm(word));
  return (hits[nth] ?? hits[0])?.s ?? cues[i].start;
};

// ---------- kinetic type ----------
export type KWord = {text: string; at: number; color?: string};
/** Lines of words; each word slides up out of a mask at its own time (eased, 0.45 s). */
export const KineticLines: React.FC<{lines: KWord[][]; size: number; color: string; font: string; weight?: number;
  align?: 'left' | 'center'; lineGap?: number; tracking?: number}> =
  ({lines, size, color, font, weight = 700, align = 'left', lineGap = 0.12, tracking = -0.02}) => {
  const t = useT();
  return (
    <div style={{display: 'flex', flexDirection: 'column', alignItems: align === 'center' ? 'center' : 'flex-start', gap: size * lineGap}}>
      {lines.map((line, li) => (
        <div key={li} style={{display: 'flex', flexWrap: 'nowrap', gap: size * 0.32, overflow: 'hidden'}}>
          {line.map((w, wi) => {
            const p = prog(t, w.at, 0.45);
            return (
              <span key={wi} style={{display: 'inline-block', fontFamily: font, fontWeight: weight, fontSize: size, lineHeight: 1.2,
                letterSpacing: `${tracking}em`, color: w.color ?? color, transform: `translateY(${(1 - p) * 125}%)`}}>{w.text}</span>
            );
          })}
        </div>
      ))}
    </div>
  );
};

// ---------- flat shapes ----------
/** Solid rectangle that grows from one edge (eased). */
export const Bar: React.FC<{x: number; y: number; w: number; h: number; color: string; at: number; d?: number;
  from?: 'left' | 'right' | 'top' | 'bottom'}> = ({x, y, w, h, color, at, d = 0.6, from = 'left'}) => {
  const p = prog(useT(), at, d);
  const sx = from === 'left' || from === 'right' ? p : 1, sy = from === 'top' || from === 'bottom' ? p : 1;
  const origin = {left: '0% 50%', right: '100% 50%', top: '50% 0%', bottom: '50% 100%'}[from];
  return <div style={{position: 'absolute', left: x, top: y, width: w, height: h, background: color,
    transform: `scale(${sx}, ${sy})`, transformOrigin: origin}} />;
};

/** Full-frame wipe centred on `cut`: a solid panel (plus a thin lead bar) sweeps in, covers at `cut`, sweeps out. */
export const Wipe: React.FC<{cut: number; color: string; lead?: string; d?: number; dir?: 1 | -1}> = ({cut, color, lead, d = 0.32, dir = 1}) => {
  const t = useT();
  if (t < cut - d || t > cut + d) return null;
  const inP = prog(t, cut - d, d, EASE_IN_OUT), outP = prog(t, cut, d, EASE_IN_OUT);
  // panel covers from left edge to right edge, then leaves to the right (dir 1)
  const x0 = t < cut ? -100 + inP * 100 : outP * 100;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', top: 0, bottom: 0, left: `${dir * x0}%`, width: '100%', background: color}} />
      {lead ? <div style={{position: 'absolute', top: 0, bottom: 0, width: 24, background: lead,
        left: `calc(${dir * x0}% + ${t < cut ? '100% - 24px' : '0px'})`}} /> : null}
    </AbsoluteFill>
  );
};

// ---------- UI in a thin browser frame, with an eased camera and callouts ----------
export type CamKey = {at: number; cx: number; cy: number; z: number}; // focus point in image px, zoom x fit
export type Callout = {kind: 'box' | 'underline'; x: number; y: number; w: number; h: number; at: number; until?: number};

const camAt = (t: number, keys: CamKey[]) => {
  if (t <= keys[0].at) return keys[0];
  for (let i = 1; i < keys.length; i++) {
    const a = keys[i - 1], b = keys[i];
    if (t <= b.at) {
      const p = interpolate(t, [a.at, b.at], [0, 1], {easing: EASE_IN_OUT});
      return {at: t, cx: a.cx + (b.cx - a.cx) * p, cy: a.cy + (b.cy - a.cy) * p, z: a.z + (b.z - a.z) * p};
    }
  }
  return keys[keys.length - 1];
};

/** Thin flat browser chrome (no URL text), radius <= 4 px. The screenshot never leaves its viewport and the
 *  camera is clamped so nothing outside the supplied crop can appear. `maxScale` caps upscaling for legibility. */
export const BrowserFrame: React.FC<{src: string; iw: number; ih: number; x: number; y: number; w: number; h: number;
  keys: CamKey[]; callouts?: Callout[]; accent: string; chrome: string; border: string; page?: string; maxScale?: number}> =
  ({src, iw, ih, x, y, w, h, keys, callouts = [], accent, chrome, border, page = '#ffffff', maxScale = 2.1}) => {
  const t = useT();
  const BAR = 30, vw = w - 2, vh = h - BAR - 2;
  const fit = Math.min(vw / iw, vh / ih);
  const c = camAt(t, keys);
  const s = Math.min(fit * c.z, maxScale);
  const sw = iw * s, sh = ih * s;
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const tx = sw <= vw ? (vw - sw) / 2 : clamp(vw / 2 - c.cx * s, vw - sw, 0);
  const ty = sh <= vh ? (vh - sh) / 2 : clamp(vh / 2 - c.cy * s, vh - sh, 0);
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: h, border: `1px solid ${border}`, borderRadius: 4,
      overflow: 'hidden', background: page}}>
      <div style={{height: BAR, background: chrome, borderBottom: `1px solid ${border}`, display: 'flex', alignItems: 'center', gap: 8, paddingLeft: 14}}>
        {[0, 1, 2].map((i) => <div key={i} style={{width: 9, height: 9, background: border}} />)}
      </div>
      <div style={{position: 'relative', width: vw, height: vh, overflow: 'hidden'}}>
        <div style={{position: 'absolute', left: tx, top: ty, width: sw, height: sh}}>
          <Img src={staticFile(src)} style={{width: sw, height: sh, display: 'block'}} />
          {callouts.map((k, i) => {
            if (t < k.at || (k.until !== undefined && t > k.until + 0.3)) return null;
            const p = prog(t, k.at, 0.5);
            const out = k.until !== undefined ? 1 - prog(t, k.until, 0.3) : 1;
            const X = k.x * s, Y = k.y * s, W = k.w * s, H = k.h * s;
            return k.kind === 'underline'
              ? <div key={i} style={{position: 'absolute', left: X, top: Y + H + 4, width: W * p * out, height: 6, background: accent}} />
              : <div key={i} style={{position: 'absolute', left: X - 8, top: Y - 8, width: W + 16, height: H + 16,
                  border: `4px solid ${accent}`, clipPath: `inset(0 ${(1 - p * out) * 100}% 0 0)`}} />;
          })}
        </div>
      </div>
    </div>
  );
};

/** Horizontal push: content enters from the right over d seconds (eased); `exitAt` pushes it out to the left. */
export const Push: React.FC<{enterAt?: number; exitAt?: number; d?: number; children: React.ReactNode}> = ({enterAt, exitAt, d = 0.45, children}) => {
  const t = useT();
  const inX = enterAt === undefined ? 0 : (1 - prog(t, enterAt, d, EASE_IN_OUT)) * 100;
  const outX = exitAt === undefined ? 0 : -prog(t, exitAt, d, EASE_IN_OUT) * 100;
  return <AbsoluteFill style={{transform: `translateX(${inX + outX}%)`}}>{children}</AbsoluteFill>;
};

// ---------- captions ----------
/** Solid caption bar (opaque, square), current word highlighted. `hide` lists cue indexes that are already on
 *  screen as kinetic type, so the same words are not shown twice. The last cue holds to the end. */
export const CaptionBar: React.FC<{cues: Cue[]; hide?: number[]; font: string; bar: string; on: string; off: string;
  size?: number; bottom?: number}> = ({cues, hide = [], font, bar, on, off, size = 50, bottom = 56}) => {
  const t = useT();
  const last = cues.length - 1;
  const i = cues.findIndex((c, k) => t >= c.start && (t < c.end || k === last));
  if (i < 0 || hide.includes(i)) return null;
  const cue = cues[i];
  let cur = -1; cue.lines.flat().forEach((w, k) => { if (t >= w.s - 0.03) cur = k; });
  let idx = 0;
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: bottom, pointerEvents: 'none'}}>
      <div style={{background: bar, padding: '12px 34px 16px', fontFamily: font, fontSize: size, lineHeight: 1.3, textAlign: 'center'}}>
        {cue.lines.map((line, li) => (
          <div key={li}>{line.map((w, wi) => { const k = idx++;
            return <span key={wi} style={{color: k === cur ? on : off}}>{w.w}{wi < line.length - 1 ? ' ' : ''}</span>; })}</div>
        ))}
      </div>
    </AbsoluteFill>
  );
};
