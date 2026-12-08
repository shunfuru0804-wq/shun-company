# 蓄積するパネル（AccumulatingPanel）
- ファイル名：accumulating-panel.md
- 使う場面：話に合わせて、画面上部のパネルが少しずつ埋まっていく。リスト、チェックリスト、格付け（ティア表）。「全部埋まるまで見たい」という引きになる
- 見た目の説明：黒い半透明の角丸パネルを固定し、項目が発話のタイミングで現れる
  - list：項目が左から滑り込む
  - checklist：最初から薄い文字で並び、タイミングで真紅のチェックが付いて白くなる
  - tier：S/A/B/C などの行に、チップが置かれていく
- 変えられる値：layout（list）、items（[{label, atFrame, slot?}]。slotはtierの行名）、title、tiers（['S','A','B','C']）、position（top）、fontSize（44）
- 出典：talk-reel-library 技法7（Ali AbdaalのShortsの上部パネル）
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/parts/AccumulatingPanel.tsx
import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {BRAND, sans} from './shared';

export type PanelItem = {label: string; atFrame: number; slot?: string};

export const AccumulatingPanel: React.FC<{
  layout?: 'list' | 'checklist' | 'tier';
  items: PanelItem[];
  title?: string;
  tiers?: string[];
  position?: 'top' | 'center';
  fontSize?: number;
}> = ({layout = 'list', items, title, tiers = ['S', 'A', 'B', 'C'], position = 'top', fontSize = 44}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const appear = (at: number) => spring({frame: frame - at, fps, config: {damping: 200}, durationInFrames: 8});
  const panelIn = interpolate(frame, [0, 6], [0, 1], {extrapolateRight: 'clamp'});

  const row = (children: React.ReactNode, key: React.Key, style: React.CSSProperties = {}) => (
    <div key={key} style={{display: 'flex', alignItems: 'center', gap: 16, minHeight: fontSize * 1.5, ...style}}>
      {children}
    </div>
  );

  let body: React.ReactNode;
  if (layout === 'tier') {
    body = tiers.map((tier, ti) =>
      row(
        <>
          <div style={{width: fontSize * 1.4, height: fontSize * 1.4, borderRadius: 10, backgroundColor: ti === 0 ? BRAND.accent : BRAND.blue, color: BRAND.white, display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 900}}>{tier}</div>
          <div style={{display: 'flex', flexWrap: 'wrap', gap: 10}}>
            {items
              .filter((it) => it.slot === tier)
              .map((it, i) => {
                const p = appear(it.atFrame);
                return (
                  <div key={i} style={{padding: '6px 16px', borderRadius: 999, backgroundColor: 'rgba(255,255,255,0.12)', color: BRAND.white, fontWeight: 700, opacity: p, transform: `scale(${0.7 + 0.3 * p})`}}>
                    {it.label}
                  </div>
                );
              })}
          </div>
        </>,
        tier,
        {borderTop: ti ? '1px solid rgba(255,255,255,0.15)' : undefined, paddingTop: 6},
      ),
    );
  } else if (layout === 'checklist') {
    body = items.map((it, i) => {
      const p = appear(it.atFrame);
      return row(
        <>
          <div style={{width: fontSize, height: fontSize, borderRadius: 8, border: '3px solid rgba(255,255,255,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', backgroundColor: p > 0.01 ? BRAND.accent : 'transparent', borderColor: p > 0.01 ? BRAND.accent : 'rgba(255,255,255,0.5)'}}>
            <span style={{color: BRAND.white, fontWeight: 900, transform: `scale(${p})`}}>✓</span>
          </div>
          <div style={{color: p > 0.5 ? BRAND.white : BRAND.dim, fontWeight: 700}}>{it.label}</div>
        </>,
        i,
      );
    });
  } else {
    body = items.map((it, i) => {
      const p = appear(it.atFrame);
      return row(
        <>
          <div style={{color: BRAND.accent, fontWeight: 900, minWidth: fontSize}}>{i + 1}</div>
          <div style={{color: BRAND.white, fontWeight: 700}}>{it.label}</div>
        </>,
        i,
        {opacity: p, transform: `translateX(${(1 - p) * -40}px)`},
      );
    });
  }

  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: position === 'top' ? 'flex-start' : 'center'}}>
      <div style={{marginTop: position === 'top' ? 180 : 0, width: '86%', padding: 32, borderRadius: 28, backgroundColor: BRAND.panel, fontFamily: sans, fontSize, opacity: panelIn, transform: `translateY(${(1 - panelIn) * -20}px)`}}>
        {title ? <div style={{color: BRAND.white, fontWeight: 900, fontSize: fontSize * 1.1, marginBottom: 12}}>{title}</div> : null}
        {body}
      </div>
    </AbsoluteFill>
  );
};
```

## 使い方の例
`<AccumulatingPanel layout="checklist" title="続く人の3つの習慣" items={[{label: '小さく始める', atFrame: 30}, {label: '記録する', atFrame: 120}, {label: '再開の方法を決める', atFrame: 210}]} />`
