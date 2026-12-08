# 単語ポップ字幕（PopWordCaptions）
- ファイル名：pop-word.md
- 使う場面：テンポを出したい場面。読ませる字幕ではなく、話のリズムを目で叩く。全編ではなく短い区間に使う
- 見た目の説明：語が発話の瞬間にふくらんで着地する。画面中央に1語ずつ（word）か、まとまりで（group）
  - calm（既定）：100%→112%→100% を8フレームで。跳ねない
  - bounce：85%から弾んで着地（spring、damping 14）
- 変えられる値：style（calm）、unit（word）、peakScale（1.12。1.15以下を推奨）、fontSize（96）、color（白）、y（45%）
- 出典：talk-reel-library 技法3（MrBeast型の字幕、CapCutのbounce）。トーンに合わせて既定を「跳ねない」に弱めた
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/PopWordCaptions.tsx
import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {BRAND, Word, activeGroup, groupWords, outline, sans} from './shared';

export const PopWordCaptions: React.FC<{
  words: Word[];
  style?: 'calm' | 'bounce';
  unit?: 'word' | 'group';
  peakScale?: number;
  fontSize?: number;
  color?: string;
  y?: string;
}> = ({words, style = 'calm', unit = 'word', peakScale = 1.12, fontSize = 96, color = BRAND.white, y = '45%'}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const groups = unit === 'word' ? words.map((w) => [w]) : groupWords(words, 10);
  const group = activeGroup(groups, t, 0.1);
  if (!group) return null;

  const scaleOf = (w: Word) => {
    const f = frame - Math.round(w.start * fps);
    if (f < 0) return 1;
    if (style === 'bounce') return 0.85 + 0.15 * spring({frame: f, fps, config: {damping: 14}});
    return interpolate(f, [0, 3, 8], [1, peakScale, 1], {extrapolateRight: 'clamp', easing: Easing.out(Easing.quad)});
  };

  return (
    <AbsoluteFill style={{alignItems: 'center'}}>
      <div style={{position: 'absolute', top: y, width: '90%', textAlign: 'center', fontFamily: sans, fontWeight: 900, fontSize, color, ...outline(10)}}>
        {group.map((w, i) => (
          <span key={i} style={{display: 'inline-block', opacity: t >= w.start ? 1 : 0, transform: `scale(${scaleOf(w)})`}}>
            {w.text}
          </span>
        ))}
      </div>
    </AbsoluteFill>
  );
};
```

## 使い方の例
`<Sequence from={300} durationInFrames={120}><PopWordCaptions words={wordsOfThisPart} /></Sequence>`
（Sequenceの中では時間が0から数え直されるので、words はその区間の先頭を0秒にずらして渡す）
