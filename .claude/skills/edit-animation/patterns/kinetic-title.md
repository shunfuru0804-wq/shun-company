# キネティックタイトル（KineticTitle）
- ファイル名：kinetic-title.md
- 使う場面：タイトル、決め台詞、章の見出しを全画面で見せる
- 見た目の説明：語ごとに時間差で、下から覗くように現れる（行ごとのマスク）。強調語だけ真紅で少し大きい。区切りたい所に半角スペースを入れると、そこが1語になる
- 変えられる値：lines（[{text, emphasis?}]）、startFrame（0）、staggerFrames（3）、lineGapFrames（8）、fontSize（100）、color（白）、accent（真紅）
- 出典：talk-reel-library 技法4（Iman Gadzhi冒頭のキネティックタイポグラフィ、KineticTextテンプレートのprops設計）
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/KineticTitle.tsx
import React from 'react';
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {BRAND, outline, sans} from './shared';

export type KineticLine = {text: string; emphasis?: string[]};

export const KineticTitle: React.FC<{
  lines: KineticLine[];
  startFrame?: number;
  staggerFrames?: number;
  lineGapFrames?: number;
  fontSize?: number;
  color?: string;
  accent?: string;
}> = ({lines, startFrame = 0, staggerFrames = 3, lineGapFrames = 8, fontSize = 100, color = BRAND.white, accent = BRAND.accent}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  let order = 0;
  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', gap: fontSize * 0.15}}>
      {lines.map((line, li) => {
        const tokens = line.text.split(/[ 　]+/).filter(Boolean);
        return (
          <div key={li} style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: fontSize * 0.12}}>
            {tokens.map((tok, ti) => {
              const delay = startFrame + li * lineGapFrames + order++ * staggerFrames;
              const p = spring({frame: frame - delay, fps, config: {damping: 200}, durationInFrames: 10});
              const em = line.emphasis?.includes(tok) ?? false;
              return (
                <span key={ti} style={{display: 'inline-block', overflow: 'hidden', paddingBottom: fontSize * 0.08}}>
                  <span
                    style={{
                      display: 'inline-block',
                      transform: `translateY(${(1 - p) * 110}%) scale(${em ? 1.1 : 1})`,
                      fontFamily: sans,
                      fontWeight: 900,
                      fontSize,
                      lineHeight: 1.15,
                      color: em ? accent : color,
                      ...outline(8),
                    }}
                  >
                    {tok}
                  </span>
                </span>
              );
            })}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
```

## 使い方の例
`<KineticTitle lines={[{text: '体を 変えたいのに'}, {text: '続かない 理由', emphasis: ['続かない']}]} />`
