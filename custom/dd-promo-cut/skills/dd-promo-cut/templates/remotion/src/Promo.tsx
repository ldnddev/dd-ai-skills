import React from 'react';
import {AbsoluteFill, Sequence, Html5Audio, staticFile, interpolate, useCurrentFrame} from 'remotion';
import {Fonts, PhoneShot, ImageShot, TextCard, BrandCard, FadeIn} from './components';
import {Captions} from './Captions';
import {spec, Shot} from './spec';

const {fps, total, crossfade: X, endFade} = spec;

const render = (s: Shot) => {
  switch (s.kind) {
    case 'phones': return <PhoneShot srcs={s.srcs} w={s.w} h={s.h} push={s.push} />;
    case 'image': return <ImageShot src={s.src} w={s.w} h={s.h} top={s.top} border={s.border} push={s.push} />;
    case 'text': return <TextCard lines={s.lines} />;
    case 'brand': return <BrandCard icon={s.icon} title={s.title} subtitle={s.subtitle} cta={s.cta} note={s.note} />;
  }
};

const EndFade: React.FC = () => {
  const f = useCurrentFrame();
  const o = interpolate(f, [(total - endFade) * fps, total * fps], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <AbsoluteFill style={{background: spec.theme.bg, opacity: o}} />;
};

// Each shot runs from start - X/2 to next start + X/2 and fades in over X: crossfades centred on the cut points.
export const Promo: React.FC = () => (
  <AbsoluteFill style={{background: spec.theme.bg}}>
    <Fonts />
    {spec.shots.map((s, i) => {
      const from = i === 0 ? 0 : s.start - X / 2;
      const to = i < spec.shots.length - 1 ? spec.shots[i + 1].start + X / 2 : total;
      return (
        <Sequence key={i} from={Math.round(from * fps)} durationInFrames={Math.round((to - from) * fps)}>
          <FadeIn frames={i === 0 ? 0 : Math.round(X * fps)}>{render(s)}</FadeIn>
        </Sequence>
      );
    })}
    <Captions />
    {/* End fade sits above the captions: card and final caption stay fully visible until total - endFade, then fade together. */}
    {endFade > 0 ? <EndFade /> : null}
    <Html5Audio src={staticFile(spec.audio)} />
  </AbsoluteFill>
);
