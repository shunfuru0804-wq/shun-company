# 押し出し字幕（SmoothPushCaptions）
- ファイル名：smooth-push.md
- 使う場面：語りの見せ場。言葉が1つずつ現れ、前の言葉が滑らかに押し出されて行全体が中央に寄り直す。上品で、映画の字幕に近い印象
- 見た目の説明：語が現れるたびに6フレームで幅が開き、行全体が中央に寄り直す。主役の語は太いゴシック、つなぎ語（sub=true）は小さい明朝で添える2層の文字組み
  - push（既定）：まとまりの中で語が積み重なる
  - replace：1語ずつ入れ替わる
- 変えられる値：mode（push）、fontSize（72）、subScale（0.55）、gap（10）、bottom（30%）、maxChars（12）、color（白）、subColor（薄い白）
- 出典：talk-reel-library 技法2（Graham Wilson「Smooth Captions」）。参照先の指示書がなくても動くよう自作
- 状態：確認済み

## 単語データの用意
`.json` の words のうち、「の」「は」「を」「って」などのつなぎ語に `"sub": true` を付ける（編集担当が校正のときに付ける）。

## Remotionのコード
```tsx
// motion/src/parts/SmoothPushCaptions.tsx
import React from 'react';
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {measureText} from '@remotion/layout-utils';
import {BRAND, Word, activeGroup, groupWords, outline, sans, serif} from './shared';

export const SmoothPushCaptions: React.FC<{
  words: Word[];
  mode?: 'push' | 'replace';
  fontSize?: number;
  subScale?: number;
  gap?: number;
  bottom?: string;
  maxChars?: number;
  color?: string;
  subColor?: string;
}> = ({words, mode = 'push', fontSize = 72, subScale = 0.55, gap = 10, bottom = '30%', maxChars = 12, color = BRAND.white, subColor = BRAND.dim}) => {
  const frame = useCurrentFrame();
  const {fps, width} = useVideoConfig();
  const t = frame / fps;
  const groups = mode === 'replace' ? words.map((w) => [w]) : groupWords(words, maxChars);
  const group = activeGroup(groups, t);
  if (!group) return null;

  const items = group.map((w) => {
    const size = w.sub ? fontSize * subScale : fontSize;
    const font = w.sub ? serif : sans;
    const weight = w.sub ? '500' : '900';
    const m = measureText({text: w.text, fontFamily: font, fontSize: size, fontWeight: weight});
    const p = spring({frame: frame - Math.round(w.start * fps), fps, config: {damping: 200}, durationInFrames: 6});
    return {w, size, font, weight, width: m.width, p};
  });
  const total = items.reduce((s, it) => s + (it.width + gap) * it.p, 0) - gap;
  let x = width / 2 - Math.max(total, 0) / 2;

  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: 0, right: 0, bottom, height: fontSize * 1.4}}>
        {items.map((it, i) => {
          const left = x;
          x += (it.width + gap) * it.p;
          return (
            <span
              key={i}
              style={{
                position: 'absolute',
                left,
                bottom: 0,
                fontFamily: it.font,
                fontWeight: Number(it.weight),
                fontSize: it.size,
                lineHeight: 1.2,
                whiteSpace: 'nowrap',
                color: it.w.sub ? subColor : color,
                opacity: it.p,
                transform: `translateY(${(1 - it.p) * 10}px)`,
                ...outline(it.w.sub ? 4 : 8),
              }}
            >
              {it.w.text}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
```

## 使い方の例
`<SmoothPushCaptions words={words} />`（つなぎ語に sub: true を付けた words を渡す）
