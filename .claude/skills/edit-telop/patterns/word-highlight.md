# 話している単語の強調字幕（WordHighlightCaptions）
- ファイル名：word-highlight.md
- 使う場面：話す動画の標準の字幕。今話している場所が目で追える
- 見た目の説明：1画面に1つのまとまり（最大14文字）を表示。まとまりが入れ替わるときに4フレームで浮かび上がる。強調の仕方は3種類
  - grow（既定）：全部白のまま、今話している語だけ少し大きく・太く（落ち着いたトーン向け）
  - color：今話している語だけ真紅
  - karaoke：話し終えた語は白、今の語は真紅、これからの語は薄い白
- 変えられる値：mode（grow）、activeColor（真紅）、baseColor（白）、fontSize（64）、bottom（27%）、maxChars（14）、offsetSec（0）
- 出典：talk-reel-library 技法1（Hormozi型のグループ字幕、カラオケ字幕）。日本語は空白で区切れないので、公式の @remotion/captions のページ分割ではなく groupWords で分ける
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/WordHighlightCaptions.tsx
import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {BRAND, Word, activeGroup, groupWords, outline, sans} from './shared';

export type {Word} from './shared';

export const WordHighlightCaptions: React.FC<{
  words: Word[];
  mode?: 'grow' | 'color' | 'karaoke';
  activeColor?: string;
  baseColor?: string;
  fontSize?: number;
  bottom?: string;
  maxChars?: number;
  offsetSec?: number;
}> = ({words, mode = 'grow', activeColor = BRAND.accent, baseColor = BRAND.white, fontSize = 64, bottom = '27%', maxChars = 14, offsetSec = 0}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps + offsetSec;
  const group = activeGroup(groupWords(words, maxChars), t);
  if (!group) return null;
  const enter = interpolate((t - group[0].start) * fps, [0, 4], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{alignItems: 'center'}}>
      <div style={{position: 'absolute', bottom, width: '92%', textAlign: 'center', fontFamily: sans, fontSize, opacity: enter, transform: `translateY(${(1 - enter) * 12}px)`, ...outline(8)}}>
        {group.map((w, i) => {
          const active = t >= w.start && t <= w.end;
          const spoken = t > w.end;
          const color =
            mode === 'grow' ? baseColor : mode === 'color' ? (active ? activeColor : baseColor) : active ? activeColor : spoken ? baseColor : BRAND.dim;
          const grow = mode === 'grow' && active;
          return (
            <span key={i} style={{display: 'inline-block', color, fontWeight: grow ? 900 : 700, transform: `scale(${grow ? 1.08 : 1})`}}>
              {w.text}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
```

## 使い方の例
`<WordHighlightCaptions words={words} />`（落ち着いた既定）／`<WordHighlightCaptions words={words} mode="karaoke" />`
