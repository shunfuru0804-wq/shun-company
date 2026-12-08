# 話者レイヤーの移動＋パンチズーム（MovingTalkLayer）
- ファイル名：moving-talk-layer.md
- 使う場面：話者を全画面に出しっぱなしにせず、場面ごとに窓の位置と大きさを変える。図解やパネルを出すときに話者を小さく端へ寄せる。要所で画角をぐっと寄せる（パンチイン）
- 見た目の説明：
  - inset（既定）：角の丸い長方形の窓。場面が変わると6フレームで位置と大きさが移る
  - cutout：人物を切り抜いた透明の素材を使う。文字を頭の後ろに回す（behind-text）ときは、children に文字を入れると話者の後ろに描かれる
  - パンチイン：指定したフレームから数フレームで1.08倍に寄る
- 変えられる値：src、presets（[{atFrame, preset}]）、mode（inset）、transitionFrames（6）、radius（36）、punchIns（[{atFrame, durationFrames, scale}]）、trimBeforeSec（0）
  - preset：full／top／center／bottom-left／bottom-right／left／right
- 出典：talk-reel-library 技法10（Shuto Yokoyama「理想の生き方」のインセット移動、Floating Talking Head、Text Behind Head）
- 状態：確認済み（cutoutは前処理した素材が必要）

## cutoutの前処理（Remotionの外で行う）
人物の切り抜きはRemotionだけではできない。RVM（Robust Video Matting）や rembg で、背景が透明な動画（WebM VP9 か ProRes 4444）を先に作り、`motion/public/` に置く。これは別の作業として、時間がかかることをSHUNに伝える。

## Remotionのコード
```tsx
// motion/src/parts/MovingTalkLayer.tsx
import React from 'react';
import {AbsoluteFill, Easing, OffthreadVideo, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

type Preset = 'full' | 'top' | 'center' | 'bottom-left' | 'bottom-right' | 'left' | 'right';
type Rect = {x: number; y: number; w: number; h: number};

const RECTS: Record<Preset, Rect> = {
  full: {x: 0, y: 0, w: 1080, h: 1920},
  top: {x: 90, y: 140, w: 900, h: 900},
  center: {x: 140, y: 560, w: 800, h: 800},
  'bottom-left': {x: 60, y: 1180, w: 520, h: 620},
  'bottom-right': {x: 500, y: 1180, w: 520, h: 620},
  left: {x: 40, y: 520, w: 560, h: 880},
  right: {x: 480, y: 520, w: 560, h: 880},
};

export const MovingTalkLayer: React.FC<{
  src: string;
  presets: {atFrame: number; preset: Preset}[];
  mode?: 'inset' | 'cutout';
  transitionFrames?: number;
  radius?: number;
  punchIns?: {atFrame: number; durationFrames: number; scale?: number}[];
  trimBeforeSec?: number;
  children?: React.ReactNode;
}> = ({src, presets, mode = 'inset', transitionFrames = 6, radius = 36, punchIns = [], trimBeforeSec = 0, children}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const sorted = [...presets].sort((a, b) => a.atFrame - b.atFrame);
  const idx = Math.max(0, sorted.findIndex((p, i) => frame >= p.atFrame && (i === sorted.length - 1 || frame < sorted[i + 1].atFrame)));
  const cur = RECTS[sorted[idx]?.preset ?? 'full'];
  const prev = RECTS[sorted[idx - 1]?.preset ?? sorted[idx]?.preset ?? 'full'];
  const t = interpolate(frame, [sorted[idx]?.atFrame ?? 0, (sorted[idx]?.atFrame ?? 0) + transitionFrames], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
  const mix = (a: number, b: number) => a + (b - a) * t;
  const rect: Rect = idx === 0 ? cur : {x: mix(prev.x, cur.x), y: mix(prev.y, cur.y), w: mix(prev.w, cur.w), h: mix(prev.h, cur.h)};
  const sx = width / 1080;
  const sy = height / 1920;

  const punch = punchIns.reduce((s, p) => {
    const k = interpolate(frame, [p.atFrame, p.atFrame + 4, p.atFrame + p.durationFrames - 4, p.atFrame + p.durationFrames], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
    return Math.max(s, 1 + ((p.scale ?? 1.08) - 1) * k);
  }, 1);
  const isFull = rect.w >= 1079 && rect.h >= 1919;

  return (
    <AbsoluteFill>
      {children}
      <div
        style={{
          position: 'absolute',
          left: rect.x * sx,
          top: rect.y * sy,
          width: rect.w * sx,
          height: rect.h * sy,
          borderRadius: mode === 'inset' && !isFull ? radius : 0,
          overflow: 'hidden',
          boxShadow: mode === 'inset' && !isFull ? '0 20px 60px rgba(0,0,0,0.45)' : undefined,
        }}
      >
        <OffthreadVideo
          src={staticFile(src)}
          trimBefore={Math.round(trimBeforeSec * fps)}
          transparent={mode === 'cutout'}
          style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${punch})`}}
        />
      </div>
    </AbsoluteFill>
  );
};
```

## 使い方の例
```tsx
<MovingTalkLayer
  src="talk1_cut.mp4"
  presets={[{atFrame: 0, preset: 'full'}, {atFrame: 240, preset: 'bottom-right'}, {atFrame: 480, preset: 'full'}]}
  punchIns={[{atFrame: 90, durationFrames: 45}]}
/>
```
図解やパネルを出す区間だけ話者を小さくし、その間に DrawOnDiagram や AccumulatingPanel を重ねる。
