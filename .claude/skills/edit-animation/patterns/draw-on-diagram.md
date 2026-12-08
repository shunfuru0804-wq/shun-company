# ドローオン図解（DrawOnDiagram）
- ファイル名：draw-on-diagram.md
- 使う場面：仕組みや手順の解説。矢印、丸、四角、自由な線が「描かれていく」。変容の螺旋モデル（PHYSICAL⇄SYSTEM⇄MIND⇄IDENTITY）のような図に向く
- 見た目の説明：要素ごとに、開始フレームから線が描かれていく。先端に小さな点が付いて進む（tip）。描き終わると、要素のラベルが0.2秒で浮かぶ
- 変えられる値：elements（下の型）、width／height（図の大きさ、1080×1080）、y（図の上端、20%）
  - 要素：kind（path／circle／rect／arrow）、x・y（位置）、d（pathのとき）、radius（circle）、w・h（rect）、length・direction（arrow）、atFrame、durationFrames（15）、color（白）、strokeWidth（6）、label、tip（false）
- 出典：talk-reel-library 技法8。公式の @remotion/paths（evolvePath）と @remotion/shapes を使う
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/DrawOnDiagram.tsx
import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {evolvePath, getLength, getPointAtLength} from '@remotion/paths';
import {makeArrow, makeCircle, makeRect} from '@remotion/shapes';
import {BRAND, outline, sans} from './shared';

export type DiagramElement = {
  kind: 'path' | 'circle' | 'rect' | 'arrow';
  x?: number;
  y?: number;
  d?: string;
  radius?: number;
  w?: number;
  h?: number;
  length?: number;
  direction?: 'right' | 'left' | 'up' | 'down';
  atFrame: number;
  durationFrames?: number;
  color?: string;
  strokeWidth?: number;
  label?: string;
  tip?: boolean;
};

const pathOf = (el: DiagramElement): string => {
  if (el.kind === 'circle') return makeCircle({radius: el.radius ?? 100}).path;
  if (el.kind === 'rect') return makeRect({width: el.w ?? 240, height: el.h ?? 120, cornerRadius: 16}).path;
  if (el.kind === 'arrow') return makeArrow({length: el.length ?? 200, headWidth: 60, headLength: 50, shaftWidth: 14, direction: el.direction ?? 'right'}).path;
  return el.d ?? '';
};

export const DrawOnDiagram: React.FC<{elements: DiagramElement[]; width?: number; height?: number; y?: string}> = ({elements, width = 1080, height = 1080, y = '20%'}) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill>
      <svg viewBox={`0 0 ${width} ${height}`} style={{position: 'absolute', top: y, left: 0, width: '100%', height: 'auto', overflow: 'visible'}}>
        {elements.map((el, i) => {
          const d = pathOf(el);
          if (!d) return null;
          const dur = el.durationFrames ?? 15;
          const p = interpolate(frame, [el.atFrame, el.atFrame + dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
          if (p <= 0) return null;
          const {strokeDasharray, strokeDashoffset} = evolvePath(p, d);
          const color = el.color ?? BRAND.white;
          const tip = el.tip && p < 1 ? getPointAtLength(d, getLength(d) * p) : null;
          const labelIn = interpolate(frame, [el.atFrame + dur, el.atFrame + dur + 6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          return (
            <g key={i} transform={`translate(${el.x ?? 0} ${el.y ?? 0})`}>
              <path d={d} fill="none" stroke={color} strokeWidth={el.strokeWidth ?? 6} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={strokeDasharray} strokeDashoffset={strokeDashoffset} />
              {tip ? <circle cx={tip.x} cy={tip.y} r={10} fill={BRAND.accent} /> : null}
              {el.label ? (
                <text x={el.kind === 'rect' ? (el.w ?? 240) / 2 : el.kind === 'circle' ? el.radius ?? 100 : 0} y={el.kind === 'rect' ? (el.h ?? 120) / 2 + 16 : el.kind === 'circle' ? (el.radius ?? 100) + 16 : -20} textAnchor={el.kind === 'path' || el.kind === 'arrow' ? 'start' : 'middle'} fill={BRAND.white} fontFamily={sans} fontWeight={900} fontSize={44} opacity={labelIn} style={outline(6)}>
                  {el.label}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};
```

## 使い方の例
```tsx
<DrawOnDiagram elements={[
  {kind: 'rect', x: 80, y: 100, w: 380, h: 140, label: 'PHYSICAL', atFrame: 0},
  {kind: 'arrow', x: 480, y: 140, length: 120, atFrame: 15},
  {kind: 'rect', x: 620, y: 100, w: 380, h: 140, label: 'SYSTEM', atFrame: 25},
  {kind: 'path', d: 'M 540 300 C 700 500, 380 600, 540 800', atFrame: 45, tip: true, color: '#C8102E'},
]} />
```
