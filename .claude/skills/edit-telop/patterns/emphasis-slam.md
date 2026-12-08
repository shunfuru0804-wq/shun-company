# 強調スラム＋ピル（EmphasisSlam）
- ファイル名：emphasis-slam.md
- 使う場面：ふだんの字幕は地味なまま、決め台詞や数字だけを「別格」で出す。落差で強調を出来事にする
- 見た目の説明：
  - slam（既定）：5フレームで1.15倍から等倍に着地し、0.3秒ほどで見える。太いゴシック、黒ふちの外に真紅のふち（二重のふち）
  - pill：真紅の角丸カプセルが左から6フレームで伸び、その上に白い文字が浮かぶ
  - どちらも最後の4フレームで消える
- 変えられる値：text、variant（slam）、durationFrames（45）、fontSize（110）、color（真紅）、y（40%）、slamScale（1.15）
- 出典：talk-reel-library 技法5（中田敦彦のYouTube大学の強調テロップ、Hormozi型のキーワードピル）
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/EmphasisSlam.tsx
import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {BRAND, sans} from './shared';

export const EmphasisSlam: React.FC<{
  text: string;
  variant?: 'slam' | 'pill';
  durationFrames?: number;
  fontSize?: number;
  color?: string;
  y?: string;
  slamScale?: number;
}> = ({text, variant = 'slam', durationFrames = 45, fontSize = 110, color = BRAND.accent, y = '40%', slamScale = 1.15}) => {
  const frame = useCurrentFrame();
  const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
  const exit = interpolate(frame, [durationFrames - 4, durationFrames], [1, 0], clamp);
  if (frame > durationFrames) return null;

  if (variant === 'pill') {
    const grow = interpolate(frame, [0, 6], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
    const textIn = interpolate(frame, [4, 8], [0, 1], clamp);
    return (
      <AbsoluteFill style={{alignItems: 'center'}}>
        <div style={{position: 'absolute', top: y, opacity: exit}}>
          <div style={{position: 'absolute', inset: 0, borderRadius: 999, backgroundColor: color, transform: `scaleX(${grow})`, transformOrigin: 'left center'}} />
          <div style={{position: 'relative', padding: `${fontSize * 0.18}px ${fontSize * 0.45}px`, fontFamily: sans, fontWeight: 900, fontSize: fontSize * 0.7, color: BRAND.white, opacity: textIn, whiteSpace: 'nowrap'}}>
            {text}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  const land = interpolate(frame, [0, 5], [slamScale, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const appear = interpolate(frame, [0, 3], [0, 1], clamp);
  const base: React.CSSProperties = {fontFamily: sans, fontWeight: 900, fontSize, lineHeight: 1.15, whiteSpace: 'pre-wrap', textAlign: 'center'};
  return (
    <AbsoluteFill style={{alignItems: 'center'}}>
      <div style={{position: 'absolute', top: y, width: '90%', transform: `scale(${land})`, opacity: appear * exit}}>
        <div style={{...base, position: 'absolute', inset: 0, color: 'transparent', WebkitTextStroke: `${fontSize * 0.22}px ${color}`}}>{text}</div>
        <div style={{...base, position: 'relative', color: BRAND.white, WebkitTextStroke: `${fontSize * 0.1}px black`, paintOrder: 'stroke fill'}}>{text}</div>
      </div>
    </AbsoluteFill>
  );
};
```

## 使い方の例
`<Sequence from={420} durationInFrames={45}><EmphasisSlam text="続け方が9割" /></Sequence>`
`<Sequence from={600} durationInFrames={50}><EmphasisSlam text="90日で土台を作る" variant="pill" /></Sequence>`
