# ズームカット
- ファイル名：zoom-cut.md
- 使う場面：話す動画で、同じ画角が続いて単調になるのを防ぐ
- 見た目の説明：区間ごとに、等倍（1.0）と寄り（1.15）を交互に切り替える。切り替えはカットの瞬間だけ（ズームの動きは付けない）
- 変えられる値：寄りの倍率（1.15。強めなら1.25）、寄せる位置（顔の位置。ふつうは画面中央より少し上 = 45%）
- 出典：自作
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/ZoomCutVideo.tsx
import React from 'react';
import {OffthreadVideo, Sequence, staticFile, useVideoConfig} from 'remotion';

export type Cut = {startSec: number; endSec: number};

export const ZoomCutVideo: React.FC<{src: string; cuts: Cut[]; zoom?: number; focusY?: string}> = ({src, cuts, zoom = 1.15, focusY = '45%'}) => {
  const {fps} = useVideoConfig();
  let from = 0;
  return (
    <>
      {cuts.map((c, i) => {
        const start = Math.round(c.startSec * fps);
        const len = Math.round((c.endSec - c.startSec) * fps);
        const scale = i % 2 === 1 ? zoom : 1;
        const el = (
          <Sequence key={i} from={from} durationInFrames={len}>
            <OffthreadVideo
              src={staticFile(src)}
              trimBefore={start}
              style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${scale})`, transformOrigin: `50% ${focusY}`}}
            />
          </Sequence>
        );
        from += len;
        return el;
      })}
    </>
  );
};
```

## 使い方の例
`<ZoomCutVideo src="talk1_cut.mp4" cuts={[{startSec: 0, endSec: 4.2}, {startSec: 4.2, endSec: 9.8}]} />`
無音カット済みの動画を、話の区切り（文の切れ目）ごとに区間に分けて渡すと自然になる。
