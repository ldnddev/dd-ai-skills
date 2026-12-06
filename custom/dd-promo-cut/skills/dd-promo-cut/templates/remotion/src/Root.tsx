import {Composition} from 'remotion';
import {Promo} from './Promo';
import {spec} from './spec';
export const Root: React.FC = () => (
  <Composition id="Promo" component={Promo} durationInFrames={Math.round(spec.total * spec.fps)}
    fps={spec.fps} width={spec.width} height={spec.height} />
);
