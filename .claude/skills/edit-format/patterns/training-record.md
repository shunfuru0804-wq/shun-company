# トレーニング記録型
- ファイル名：training-record.md
- 使う場面：HYROX・トレーニングの話さない素材をつなぐリール
- 見た目の説明：
  - 1カット1.5〜3秒。見せ場（スレッド、ウォールボール、ゴールなど）の順に並べる
  - 最初のカットに edit-telop の「ポップのフック」で一言（例：「HYROXまで残り30日」）
  - カットの間は edit-transition の「スライド」か切り替えなし。全部に入れず、流れが変わる所だけ
  - 最後のカットで記録や数字を edit-animation の「カウントアップ」で出す
- 変えられる値：各カットの素材と開始秒、1カットの長さ、フックの文言、最後の数字
- 出典：自作
- 状態：確認済み

## Remotionのコード
```tsx
// motion/src/formats/TrainingRecord.tsx
import React from 'react';
import {AbsoluteFill, OffthreadVideo, Sequence, staticFile, useVideoConfig} from 'remotion';
import {PopHook} from '../parts/PopHook';
import {CountUp} from '../parts/CountUp';

export type Clip = {src: string; startSec: number; lengthSec: number};

export const TrainingRecord: React.FC<{clips: Clip[]; hook: string; finalValue: number; finalLabel: string}> = ({clips, hook, finalValue, finalLabel}) => {
  const {fps} = useVideoConfig();
  let from = 0;
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      {clips.map((c, i) => {
        const len = Math.round(c.lengthSec * fps);
        const el = (
          <Sequence key={i} from={from} durationInFrames={len}>
            {/* 長さは Sequence の durationInFrames で区切る */}
            <OffthreadVideo src={staticFile(c.src)} trimBefore={Math.round(c.startSec * fps)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
          </Sequence>
        );
        from += len;
        return el;
      })}
      <Sequence durationInFrames={Math.round(2 * fps)}><PopHook text={hook} /></Sequence>
      <Sequence from={from - Math.round(clips[clips.length - 1].lengthSec * fps)}>
        <CountUp to={finalValue} label={finalLabel} />
      </Sequence>
    </AbsoluteFill>
  );
};
```

## 使い方の例
`durationInFrames` は各カットの長さの合計×30。BGMは付けず、投稿時にInstagramアプリで付ける。
