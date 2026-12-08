# フェードしながら下から出る
- ファイル名：fade-slide-in.md
- 使う場面：CTA、補足の一言、見出し
- 見た目の説明：0.4秒かけて、40px下から元の位置へ移動しながら、透明から不透明になる
- 変えられる値：text、durationSec（0.4）、distance（40）、bottom（30%）、fontSize（60）
- 出典：自作
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/FadeSlideIn.tsx
import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont} from '@remotion/google-fonts/NotoSansJP';

const {fontFamily} = loadFont();

export const FadeSlideIn: React.FC<{text: string; durationSec?: number; distance?: number; bottom?: string; fontSize?: number}> = ({text, durationSec = 0.4, distance = 40, bottom = '30%', fontSize = 60}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = interpolate(frame, [0, durationSec * fps], [0, 1], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  return (
    <AbsoluteFill style={{alignItems: 'center'}}>
      <div style={{position: 'absolute', bottom, width: '90%', textAlign: 'center', opacity: p, transform: `translateY(${(1 - p) * distance}px)`, fontFamily, fontWeight: 800, fontSize, color: 'white', WebkitTextStroke: '8px black', paintOrder: 'stroke fill'}}>
        {text}
      </div>
    </AbsoluteFill>
  );
};
```

## 使い方の例
`<Sequence from={1050}><FadeSlideIn text="続かない時に見返せるよう保存しといて" /></Sequence>`
