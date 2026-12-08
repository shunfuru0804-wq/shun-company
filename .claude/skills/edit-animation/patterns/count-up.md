# カウントアップ
- ファイル名：count-up.md
- 使う場面：数字（日数、回数、記録、体重の変化）を強調する
- 見た目の説明：0から目標の数字まで0.8秒で数え上がる。終わりにわずかに拡大して止まる。数字は真紅、ラベルは白
- 変えられる値：to（目標の数字）、label（数字の下の言葉）、durationSec（0.8）、decimals（小数の桁、0）
- 出典：自作
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/CountUp.tsx
import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont} from '@remotion/google-fonts/NotoSansJP';

const {fontFamily} = loadFont();

export const CountUp: React.FC<{to: number; label?: string; durationSec?: number; decimals?: number}> = ({to, label, durationSec = 0.8, decimals = 0}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const end = durationSec * fps;
  const v = interpolate(frame, [0, end], [0, to], {extrapolateRight: 'clamp', easing: Easing.out(Easing.quad)});
  const pop = spring({frame: frame - end, fps, config: {damping: 10}});
  const scale = frame >= end ? 1 + 0.08 * (1 - pop) : 1;
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
      <div style={{textAlign: 'center', fontFamily, transform: `scale(${scale})`}}>
        <div style={{fontWeight: 900, fontSize: 180, color: '#C8102E', WebkitTextStroke: '10px black', paintOrder: 'stroke fill'}}>{v.toFixed(decimals)}</div>
        {label ? <div style={{fontWeight: 700, fontSize: 56, color: 'white', WebkitTextStroke: '8px black', paintOrder: 'stroke fill'}}>{label}</div> : null}
      </div>
    </AbsoluteFill>
  );
};
```

## 使い方の例
`<Sequence from={600} durationInFrames={90}><CountUp to={90} label="日で土台を作る" /></Sequence>`
