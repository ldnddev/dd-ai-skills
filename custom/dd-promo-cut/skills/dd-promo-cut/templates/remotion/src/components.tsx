import React from 'react';
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {spec} from './spec';

const C = spec.theme;
export const MONO = 'PromoMono';
export const SANS = 'PromoSans';

/** Fonts are local files in public/ (no web font fetches at render time). */
export const Fonts: React.FC = () => (
  <style>{`
    @font-face{font-family:'${MONO}';src:url('${staticFile(spec.fonts.mono)}');font-weight:100 900;}
    @font-face{font-family:'${SANS}';src:url('${staticFile(spec.fonts.sans)}');font-weight:100 900;}
  `}</style>
);

/** Very slow push across the whole shot: scale 1 -> `to`, sine in/out. No springs, no bounce. */
const usePush = (to: number) => {
  const f = useCurrentFrame(); const {durationInFrames} = useVideoConfig();
  return interpolate(f, [0, durationInFrames], [1, to], {easing: Easing.inOut(Easing.sin), extrapolateRight: 'clamp'});
};

/** One or more portrait screenshots side by side, thin square border. */
export const PhoneShot: React.FC<{srcs: string[]; w?: number; h?: number; push?: number}> = ({srcs, w = 405, h = 720, push}) => {
  const s = usePush(push ?? (srcs.length > 1 ? 1.02 : 1.03));
  return (
    <AbsoluteFill style={{background: C.bg}}>
      <div style={{position: 'absolute', top: 48, left: 0, right: 0, display: 'flex', justifyContent: 'center', gap: 72,
        transform: `scale(${s})`, transformOrigin: '50% 40%'}}>
        {srcs.map((x) => (
          <div key={x} style={{width: w, height: h, border: `2px solid ${C.border}`, background: '#000'}}>
            <Img src={staticFile(x)} style={{width: w, height: h, display: 'block'}} />
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/** A single landscape image (feature graphic, desktop screenshot). Keep top + h clear of the caption area. */
export const ImageShot: React.FC<{src: string; w: number; h: number; top: number; border?: boolean; push?: number}> = ({src, w, h, top, border, push}) => {
  const s = usePush(push ?? 1.015);
  return (
    <AbsoluteFill style={{background: C.bg}}>
      <Img src={staticFile(src)} style={{position: 'absolute', left: (spec.width - w) / 2, top, width: w, height: h,
        border: border ? `2px solid ${C.border}` : undefined, boxSizing: 'border-box', transform: `scale(${s})`, transformOrigin: '50% 50%'}} />
    </AbsoluteFill>
  );
};

/** Short stacked statement lines in mono, with a small accent rule. */
export const TextCard: React.FC<{lines: string[]}> = ({lines}) => (
  <AbsoluteFill style={{background: C.bg, alignItems: 'center', paddingTop: 230}}>
    {lines.map((l) => <div key={l} style={{fontFamily: MONO, fontSize: 76, color: C.text, lineHeight: '140px'}}>{l}</div>)}
    <div style={{width: 120, height: 4, background: C.accent, marginTop: 24}} />
  </AbsoluteFill>
);

/** Reusable title / end card: optional icon, title in mono, subtitle and CTA in sans.
 *  Centred in the area above the caption zone (bottom 220 px), so it never reads as an empty frame. */
export const BrandCard: React.FC<{icon?: string; title: string; subtitle?: string; cta?: string; note?: string}> = ({icon, title, subtitle, cta, note}) => (
  <AbsoluteFill style={{background: C.bg, alignItems: 'center', justifyContent: 'center', paddingBottom: 220}}>
    {icon ? <Img src={staticFile(icon)} style={{width: 300, height: 300}} /> : null}
    <div style={{fontFamily: MONO, fontSize: 84, color: C.text, marginTop: 20, lineHeight: 1.2}}>{title}</div>
    {subtitle ? <div style={{fontFamily: SANS, fontSize: 40, color: C.muted, marginTop: 28}}>{subtitle}</div> : null}
    {cta ? <div style={{fontFamily: SANS, fontSize: 44, color: C.text, marginTop: 36}}>{cta}</div> : null}
    {/* Optional small qualifier under the CTA (e.g. official offer terms), in the muted colour. */}
    {note ? <div style={{fontFamily: SANS, fontSize: 30, color: C.muted, marginTop: 16}}>{note}</div> : null}
  </AbsoluteFill>
);

/** Opacity fade-in; layered over the previous opaque shot it reads as a crossfade. */
export const FadeIn: React.FC<{frames: number; children: React.ReactNode}> = ({frames, children}) => {
  const f = useCurrentFrame();
  const o = frames > 0 ? interpolate(f, [0, frames], [0, 1], {extrapolateRight: 'clamp'}) : 1;
  return <AbsoluteFill style={{opacity: o}}>{children}</AbsoluteFill>;
};
