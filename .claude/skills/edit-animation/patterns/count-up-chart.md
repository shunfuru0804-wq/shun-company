# カウントアップ＋グラフ（CountUpChart）
- ファイル名：count-up-chart.md
- 使う場面：数字そのものを見せ場にする。「90日」「73%」のカウントアップ、比較の棒グラフ、推移の折れ線、割合の円
- 見た目の説明：
  - countup：数字が回って着地（数字だけなら既存の「カウントアップ」count-up.md でもよい）
  - bar：棒が時間差で伸び、値のラベルが一緒に数え上がる
  - line：折れ線が左から描かれ、点が順に現れる
  - pie：円が割合まで塗られ、中央の数字が数え上がる（data の1つ目の値を%として使う）
- 変えられる値：kind（countup）、data（[{label, value, color?}]）、startFrame（0）、durationFrames（24）、unit（''）、decimals（0）、label（countupの下の言葉）
- 出典：talk-reel-library 技法9（MrBeastの大きな数字、リベ大のグラフ）。外部のグラフライブラリは使わない（フレーム描画とぶつかるため）
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/CountUpChart.tsx
import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {evolvePath} from '@remotion/paths';
import {Pie} from '@remotion/shapes';
import {BRAND, outline, sans} from './shared';

export type ChartDatum = {label: string; value: number; color?: string};

export const CountUpChart: React.FC<{
  kind?: 'countup' | 'bar' | 'line' | 'pie';
  data: ChartDatum[];
  startFrame?: number;
  durationFrames?: number;
  unit?: string;
  decimals?: number;
  label?: string;
}> = ({kind = 'countup', data, startFrame = 0, durationFrames = 24, unit = '', decimals = 0, label}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
  const prog = (delay = 0) => interpolate(frame, [startFrame + delay, startFrame + delay + durationFrames], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const num = (v: number) => `${v.toFixed(decimals)}${unit}`;
  const big: React.CSSProperties = {fontFamily: sans, fontWeight: 900, color: BRAND.accent, ...outline(10)};
  const small: React.CSSProperties = {fontFamily: sans, fontWeight: 700, color: BRAND.white, ...outline(6)};

  if (kind === 'countup') {
    const v = (data[0]?.value ?? 0) * prog();
    return (
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
        <div style={{...big, fontSize: 200}}>{num(v)}</div>
        {label ? <div style={{...small, fontSize: 56}}>{label}</div> : null}
      </AbsoluteFill>
    );
  }

  if (kind === 'pie') {
    const target = Math.min(100, data[0]?.value ?? 0) / 100;
    const p = prog();
    return (
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
        <div style={{position: 'relative', width: 520, height: 520}}>
          <Pie radius={260} progress={1} fill="rgba(255,255,255,0.12)" style={{position: 'absolute'}} />
          <Pie radius={260} progress={target * p} fill={data[0]?.color ?? BRAND.accent} rotation={-Math.PI / 2} style={{position: 'absolute'}} />
          <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', ...small, fontSize: 110, fontWeight: 900}}>{num(target * 100 * p)}</div>
        </div>
        {data[0]?.label ? <div style={{...small, fontSize: 52, marginTop: 24}}>{data[0].label}</div> : null}
      </AbsoluteFill>
    );
  }

  const max = Math.max(...data.map((d) => d.value), 1);
  const W = 880;
  const H = 600;

  if (kind === 'bar') {
    const barW = W / data.length - 40;
    return (
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
        <div style={{width: W, height: H + 80, display: 'flex', alignItems: 'flex-end', justifyContent: 'space-around'}}>
          {data.map((d, i) => {
            const p = spring({frame: frame - startFrame - i * 4, fps, config: {damping: 200}, durationInFrames: durationFrames});
            return (
              <div key={i} style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12}}>
                <div style={{...small, fontSize: 44}}>{num(d.value * p)}</div>
                <div style={{width: barW, height: (d.value / max) * H * p, borderRadius: 12, backgroundColor: d.color ?? (i === data.length - 1 ? BRAND.accent : 'rgba(255,255,255,0.75)')}} />
                <div style={{...small, fontSize: 36}}>{d.label}</div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    );
  }

  // line
  const pts = data.map((d, i) => ({x: (i / Math.max(data.length - 1, 1)) * W, y: H - (d.value / max) * H}));
  const d = pts.map((p, i) => `${i ? 'L' : 'M'} ${p.x} ${p.y}`).join(' ');
  const p = prog();
  const {strokeDasharray, strokeDashoffset} = evolvePath(p, d);
  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      <svg viewBox={`-40 -60 ${W + 80} ${H + 140}`} style={{width: W + 80, overflow: 'visible'}}>
        <path d={d} fill="none" stroke={BRAND.accent} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={strokeDasharray} strokeDashoffset={strokeDashoffset} />
        {pts.map((pt, i) => {
          const shown = p >= i / Math.max(pts.length - 1, 1) - 0.001;
          return (
            <g key={i} opacity={shown ? 1 : 0}>
              <circle cx={pt.x} cy={pt.y} r={14} fill={BRAND.white} />
              <text x={pt.x} y={pt.y - 30} textAnchor="middle" fill={BRAND.white} fontFamily={sans} fontWeight={700} fontSize={38}>{num(data[i].value)}</text>
              <text x={pt.x} y={H + 60} textAnchor="middle" fill={BRAND.dim} fontFamily={sans} fontWeight={700} fontSize={32}>{data[i].label}</text>
            </g>
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};
```

## 使い方の例
`<CountUpChart kind="bar" unit="%" data={[{label: '1か月目', value: 30}, {label: '2か月目', value: 55}, {label: '3か月目', value: 82}]} />`
`<CountUpChart kind="pie" data={[{label: 'が3日でやめる', value: 73}]} unit="%" />`
