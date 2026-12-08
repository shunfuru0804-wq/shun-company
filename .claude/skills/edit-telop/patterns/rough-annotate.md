# 手描き注釈（RoughAnnotate）
- ファイル名：rough-annotate.md
- 使う場面：「ここ重要」を示す。マーカー、下線、丸囲み、四角囲み、取り消し線。仕組みの解説や言語化の場面と相性が良い
- 見た目の説明：開始フレームから指定の長さで、手描き風の線が引かれていく。囲む対象は、字幕やテロップの中の語（children）
- 変えられる値：type（highlight／underline／circle／box／strike）、color（highlightは半透明の真紅、それ以外は真紅）、startFrame（0）、durationFrames（12）、strokeWidth（4）、roughness（1.2）
- 出典：talk-reel-library 技法6。公式の @remotion/rough-notation を使う（`npx remotion add @remotion/rough-notation`）
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/RoughAnnotate.tsx
import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {Box, Circle, Highlight, StrikeThrough, Underline} from '@remotion/rough-notation';
import {BRAND} from './shared';

export const RoughAnnotate: React.FC<{
  children: React.ReactNode;
  type?: 'highlight' | 'underline' | 'circle' | 'box' | 'strike';
  color?: string;
  startFrame?: number;
  durationFrames?: number;
  strokeWidth?: number;
  roughness?: number;
}> = ({children, type = 'underline', color, startFrame = 0, durationFrames = 12, strokeWidth = 4, roughness = 1.2}) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [startFrame, startFrame + durationFrames], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const c = color ?? (type === 'highlight' ? 'rgba(200,16,46,0.45)' : BRAND.accent);
  const shared = {progress, roughness, seed: 7};
  switch (type) {
    case 'highlight':
      return <Highlight {...shared} color={c}>{children}</Highlight>;
    case 'circle':
      return <Circle {...shared} color={c} strokeWidth={strokeWidth}>{children}</Circle>;
    case 'box':
      return <Box {...shared} color={c} strokeWidth={strokeWidth}>{children}</Box>;
    case 'strike':
      return <StrikeThrough {...shared} color={c} strokeWidth={strokeWidth}>{children}</StrikeThrough>;
    default:
      return <Underline {...shared} color={c} strokeWidth={strokeWidth}>{children}</Underline>;
  }
};
```

## 使い方の例
テロップの中の語を囲む：
`<div style={{fontSize: 80, color: 'white'}}>大事なのは<RoughAnnotate type="circle" startFrame={10}>続け方</RoughAnnotate></div>`
