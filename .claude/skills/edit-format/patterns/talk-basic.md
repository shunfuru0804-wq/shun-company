# 語りリール基本型
- ファイル名：talk-basic.md
- 使う場面：顔出しで1つのテーマを話すリール。reel-script スキルの台本（フック→共感→本題→CTA）と対応する
- 見た目の説明：
  - 0〜2秒：フック。edit-telop の「ポップのフック」で一言を大きく
  - 2〜15秒：共感。edit-telop の「話している単語の強調字幕」。カットは edit-cut の「ズームカット」で単調さを消す
  - 15〜35秒：本題。字幕は同じ。数字が出る場面は edit-animation の「カウントアップ」
  - 35〜45秒：CTA。edit-animation の「フェードしながら下から出る」で保存・DMの一言
  - 場面の切り替えは基本なし（話しの流れを切らない）。本題に入るところだけ edit-transition の「フェード」を短く
- 変えられる値：各パートの秒数、フックの文言、強調する単語
- 出典：自作（reel-script スキルの台本の型から）
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/formats/TalkBasic.tsx
import React from 'react';
import {AbsoluteFill, Sequence, useVideoConfig} from 'remotion';
import {PopHook} from '../parts/PopHook';
import {WordHighlightCaptions, Word} from '../parts/WordHighlightCaptions';
import {ZoomCutVideo, Cut} from '../parts/ZoomCutVideo';
import {FadeSlideIn} from '../parts/FadeSlideIn';

export type TalkBasicProps = {
  video: string;        // motion/public/ に置いたファイル名
  cuts: Cut[];          // 残す区間（秒）
  words: Word[];        // 文字起こしの単語と時間（カット後の時間）
  hook: string;         // フックの一言
  cta: string;          // 最後の一言
  ctaFromSec: number;   // CTAを出し始める秒
};

export const TalkBasic: React.FC<TalkBasicProps> = ({video, cuts, words, hook, cta, ctaFromSec}) => {
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <ZoomCutVideo src={video} cuts={cuts} />
      <Sequence from={Math.round(2 * fps)}>
        <WordHighlightCaptions words={words} offsetSec={2} />
      </Sequence>
      <Sequence durationInFrames={Math.round(2 * fps)}>
        <PopHook text={hook} />
      </Sequence>
      <Sequence from={Math.round(ctaFromSec * fps)}>
        <FadeSlideIn text={cta} />
      </Sequence>
    </AbsoluteFill>
  );
};
```

## 使い方の例
Root.tsx で `durationInFrames` をカット後の長さ×30にして登録し、props に下準備で作った cuts と words（.json）を渡す。
