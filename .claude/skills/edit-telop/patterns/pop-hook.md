# ポップのフック
- ファイル名：pop-hook.md
- 使う場面：最初の1〜2秒。視聴者を止める一言を大きく出す
- 見た目の説明：0〜0.3秒で0.6倍から1.0倍へ弾むように拡大（spring）。白文字・太い黒ふち。強調語だけ真紅
- 変えられる値：text（文言）、highlight（真紅にする語。なしでも可）、fontSize（96）、y（画面上からの位置、38%）
- 出典：自作
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/PopHook.tsx
import React from 'react';
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont} from '@remotion/google-fonts/NotoSansJP';

const {fontFamily} = loadFont();

export const PopHook: React.FC<{text: string; highlight?: string; fontSize?: number; y?: string}> = ({text, highlight, fontSize = 96, y = '38%'}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame, fps, config: {damping: 12, stiffness: 180}});
  const scale = 0.6 + 0.4 * s;
  const parts = highlight && text.includes(highlight) ? text.split(highlight) : [text];
  return (
    <AbsoluteFill style={{alignItems: 'center'}}>
      <div style={{position: 'absolute', top: y, width: '90%', textAlign: 'center', transform: `scale(${scale})`, fontFamily, fontWeight: 900, fontSize, lineHeight: 1.2, color: 'white', WebkitTextStroke: '10px black', paintOrder: 'stroke fill'}}>
        {parts.length === 2 ? (<>{parts[0]}<span style={{color: '#C8102E'}}>{highlight}</span>{parts[1]}</>) : text}
      </div>
    </AbsoluteFill>
  );
};
```

## 使い方の例
`<Sequence durationInFrames={60}><PopHook text="続かないのは意志のせいじゃない" highlight="意志" /></Sequence>`
