# 共通部品（shared）
- ファイル名：_shared.md
- 使う場面：テロップ・字幕・アニメーションの型が共通で使うフォント、色、単語データの型、字幕のまとめ方。**最初に1回だけ** `motion/src/parts/shared.ts` に置く
- 出典：自作（talk-reel-library の「全技法に共通する前提」から）
- 状態：確認済み

## 前提（talk-reel-library より）
- 動きはすべて `useCurrentFrame()` で作る。CSSのtransitionや時間ベースのライブラリは使わない（書き出しで再現されない）
- トーンは「落ち着いて、シネマティック」。ポップは1.15倍以下、跳ねは控えめ、色は白＋アクセント1色まで。動かすのは強調点だけ。出入りは3〜6フレーム
- 単語データは `tools/video/video_tools.py transcribe` が出す `.json` の words（秒）。日本語は1単語が短いので、`groupWords` で読みやすい長さにまとめる

## Remotionのコード
```tsx
// motion/src/parts/shared.ts
import type React from 'react';
import {loadFont as loadSans} from '@remotion/google-fonts/NotoSansJP';
import {loadFont as loadSerif} from '@remotion/google-fonts/NotoSerifJP';

export const sans = loadSans('normal', {weights: ['400', '700', '900'], subsets: ['japanese', 'latin']}).fontFamily;
export const serif = loadSerif('normal', {weights: ['500', '700'], subsets: ['japanese', 'latin']}).fontFamily;

export const BRAND = {
  white: '#FFFFFF',
  black: '#000000',
  accent: '#C8102E', // 真紅
  blue: '#0A2A6B', // 深い青
  dim: 'rgba(255,255,255,0.55)',
  panel: 'rgba(10,10,12,0.78)',
};

// 秒で持つ。sub=true の語は「つなぎ語」（小さい明朝で添える）
export type Word = {text: string; start: number; end: number; sub?: boolean};

export const outline = (px: number): React.CSSProperties => ({
  WebkitTextStroke: `${px}px black`,
  paintOrder: 'stroke fill',
});

// 字幕を読みやすいまとまりに分ける（文字数か、間があいたら次のまとまり）
export const groupWords = (words: Word[], maxChars = 14, maxGapSec = 0.6): Word[][] => {
  const groups: Word[][] = [];
  let cur: Word[] = [];
  let len = 0;
  words.forEach((w, i) => {
    const gap = i > 0 ? w.start - words[i - 1].end : 0;
    if (cur.length && (len + w.text.length > maxChars || gap > maxGapSec)) {
      groups.push(cur);
      cur = [];
      len = 0;
    }
    cur.push(w);
    len += w.text.length;
  });
  if (cur.length) groups.push(cur);
  return groups;
};

// 今の時刻（秒）に表示するまとまり
export const activeGroup = (groups: Word[][], t: number, holdSec = 0.2): Word[] | undefined =>
  groups.find((g) => t >= g[0].start && t <= g[g.length - 1].end + holdSec);
```
