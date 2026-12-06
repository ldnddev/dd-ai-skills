import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {cues, spec} from './spec';
import {SANS} from './components';

const C = spec.theme;

/** Current word in full white, the rest a slightly dimmer solid grey. No color pops, no karaoke fill. */
export const Captions: React.FC = () => {
  const t = useCurrentFrame() / useVideoConfig().fps;
  // The last cue holds to the end of the video (it fades out with the end fade), so the final line never drops early.
  const last = cues.length - 1;
  const cue = cues.find((c, i) => t >= c.start && (t < c.end || i === last));
  if (!cue) return null;
  let cur = -1;
  cue.lines.flat().forEach((w, i) => { if (t >= w.s - 0.03) cur = i; }); // holds through small gaps
  let idx = 0;
  const bar = spec.captions?.style === 'bar';
  // Bar: solid (opaque) dark box, square corners. Outline: text stroke only.
  const box: React.CSSProperties = bar
    ? {background: spec.captions?.bar ?? '#1f2328', padding: '14px 36px 18px'}
    : {paintOrder: 'stroke fill', WebkitTextStroke: `5px ${C.outline}`};
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: bar ? 64 : 104}}>
      <div style={{fontFamily: SANS, fontWeight: 500, fontSize: 54, lineHeight: 1.3, textAlign: 'center', letterSpacing: 0.3, ...box}}>
        {cue.lines.map((line, li) => (
          <div key={li}>
            {line.map((w, wi) => {
              const i = idx++;
              return <span key={wi} style={{color: i === cur ? C.capOn : C.capOff}}>{w.w}{wi < line.length - 1 ? ' ' : ''}</span>;
            })}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};
