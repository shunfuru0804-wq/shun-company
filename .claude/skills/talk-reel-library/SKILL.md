---
name: talk-reel-library
description: トークリール×アニメーション技法10選のカタログ（字幕、強調、手描き注釈、蓄積パネル、図解、カウントアップ、話者レイヤーの移動など）。話すリールの編集で使う技法を選ぶとき、指示書を作るとき、アリトが技法を編集スキル（edit-*）の型に変換するときに使う。
---

> **この会社での使い方**
> - これは技法の**カタログ**（何ができるか、どう作るかの方針）。すぐ使えるコードは `edit-telop` `edit-animation` `edit-cut` などの `patterns/` にある
> - 編集担当：技法名で指示されたら、まず `edit-*` の `patterns/` に同じ技法があるか探す。なければこのカタログの方針どおりにその場で作り、`ops/tasks.md` に「arito：〇〇を型にする」と残す
> - アリト：このカタログの技法を1つずつ、`edit-*` の型ファイル（コードつき）に変換する。既存の型（`word-highlight` `count-up` など）と重なるものは、新しく作らずに既存の型を広げる
> - 文中の `~/workspace/reel-teardown/...` の指示書がこのパソコンにない場合は、その技法は自作する
>
> **10技法のコードの置き場所（すべてコード化済み・2026-12-08）**
> | 技法 | 型ファイル |
> |---|---|
> | 1 WordHighlightCaptions | edit-telop/patterns/word-highlight.md |
> | 2 SmoothPushCaptions | edit-telop/patterns/smooth-push.md |
> | 3 PopWordCaptions | edit-telop/patterns/pop-word.md |
> | 4 KineticTitle | edit-animation/patterns/kinetic-title.md |
> | 5 EmphasisSlam | edit-telop/patterns/emphasis-slam.md |
> | 6 RoughAnnotate | edit-telop/patterns/rough-annotate.md |
> | 7 AccumulatingPanel | edit-animation/patterns/accumulating-panel.md |
> | 8 DrawOnDiagram | edit-animation/patterns/draw-on-diagram.md |
> | 9 CountUpChart | edit-animation/patterns/count-up-chart.md |
> | 10 MovingTalkLayer | edit-cut/patterns/moving-talk-layer.md |
> 共通の部品（フォント、色、単語データ）は edit-telop/patterns/_shared.md。どの技法より先に `motion/src/parts/shared.ts` として置く

# Talk Reel Animation Library for Remotion (トークリール×アニメーション技法10選)

「トークリール×アニメーション」形式の投稿をリサーチし（Instagram実例／TikTok・YouTube形式／Remotion公式実装カタログの3方向、2026-12-07）、Claude Codeへの指示書で部品として呼び出せるアニメーション技法を10個に絞ったライブラリ。
ユーザーが新しいトークリールの指示書作成を頼んだら、まずこのライブラリから台本に合う技法を選び、技法名で指示書に組み込むこと。

## 全技法に共通する前提（指示書に毎回含める）

- すべてのアニメーションは `useCurrentFrame()` 駆動。CSS transition／時間ベースのライブラリは使わない（レンダリングで再現されない）。バネはRemotion自前の `spring()`、補間は `interpolate()` を使う。
- パッケージはRemotion本体と同一バージョンで揃える（`npx remotion add @remotion/<name>`）。
- 字幕系の入力は「単語（日本語は文節）タイミング付きデータ」が前提。Whisperのword timestampsから生成する。公式 `@remotion/captions` のページ分割APIは空白区切り前提なので、日本語は文節分割して空白を挿入するか、ページ分割を自作する。
- ユーザーのトーンは「落ち着いて、シネマティック」。派手なプリセットは既定値を弱める：ポップは scale 1.15以下、バウンスは damping を上げて跳ねを抑える、色は白＋アクセント1色まで。強調手段を増やしすぎない（実例研究の共通原則：全部動かすと強調が死ぬ。動かすのは強調点だけ、出入りは約3〜6フレームと短く、読み取り部分はゆっくり）。
- 人物マスク系（テキストを頭の後ろに回す、切り抜き話者、輪郭グロー）はRemotion単体では不可。RVM／rembg等でマスク・透明素材を前処理で作る前提を指示書に明記する。

## 技法1：WordHighlightCaptions（グループ字幕＋単語ハイライト）
- 概要：1画面に1〜4語（日本語は1文節〜短いフレーズ）を表示し、発話中の単位だけ色・太さが変わる。今話している場所が色で追える標準形。
- 元ネタ：Alex HormoziのShorts（グループ単位で丸ごと入れ替わる字幕、強調はウェイト変化のみ）、CapCut／Submagic系のカラオケハイライト。
- Remotion実装：`@remotion/captions` の `createTikTokStyleCaptions` でページ分割し、現在時刻とtoken区間を比較してアクティブ単位を装飾。出現に spring を重ねる。カラオケ式（発話済みが別色に変わる3値色分け）も同じ部品で切替可能。
- 難易度：中（日本語の文節分割だけ前処理が必要）
- 必要な入力：文節タイミングJSON（text／startMs／endMs）
- 指示書への書き方：コンポーネント名 `WordHighlightCaptions`、props＝{captions, activeColor, baseColor, fontSize, combineWithinMs}。ユーザーのトーンでは色替えより「白のまま、アクティブだけ少し大きく＋太く」を既定にする。

## 技法2：SmoothPushCaptions（押し出し字幕）
- 概要：単語（文節）が1つずつ現れ、既存の語群が滑らかに押し出されて行全体が再センタリングされる。主役語は大きく太く、つなぎ語は小さい明朝で添える2層タイポグラフィ。置き換え（replace）モードもあり。
- 元ネタ：Graham Wilson「Smooth Captions in Premiere Pro」（DTv_1cEEuc6）。Premiere Text Animator の Push 系。
- Remotion実装：公式部品はない。単語幅を事前測定し、目標X座標を interpolate／spring でフレーム補間する自作コンポーネント。
- 難易度：中〜高
- 必要な入力：文節タイミング、フォント指定（main／sub）
- 指示書への書き方：**既存の完成指示書がある**：`~/workspace/reel-teardown/DTv_1cEEuc6/Remotion指示書-ClaudeCode用.md`（日本語適応込み）。新規に作り直さず、この指示書を参照・流用する。

## 技法3：PopWordCaptions（単語ポップ／バウンス字幕）
- 概要：単語が発話の打点でポンと膨らんで着地する（scale 100%→約118%→100%）。読ませる字幕ではなく視覚リズムとして叩く形式。
- 元ネタ：MrBeast Shortsの字幕、CapCutテンプレートの bounce／pop 系、Invideo公式のキネティック字幕デモ（被写体のアクションと同期して単語を叩き込む）。
- Remotion実装：単語ごとに `spring({damping: 12〜18})` でscaleを駆動。ユーザーのトーン用には damping 200寄りの「跳ねないポップ」に弱める設定も併記する。
- 難易度：低
- 必要な入力：文節タイミング
- 指示書への書き方：コンポーネント名 `PopWordCaptions`、props＝{captions, peakScale, springConfig}。

## 技法4：KineticTitle（キネティックタイポグラフィ）
- 概要：フレーズが単語ごとに時間差（stagger）で入り、強調語だけ色・サイズが変わる全文画面テロップ。タイトルや決め台詞の提示に使う。
- 元ネタ：Iman Gadzhi冒頭の傾けたキネティックタイポグラフィ、海外解説系の全文テロップ一般。公開テンプレート `KineticText`（lines: [{text, emphasis?}] というprops設計）が実装の参考になる。
- Remotion実装：単語配列をmapし、index×遅延フレームで spring／interpolate をずらす。行ごとのマスクリビール（overflow:hidden内でtranslateY）と組み合わせ可。
- 難易度：低〜中
- 必要な入力：行テキスト、強調語の指定、行ごとの開始フレーム
- 指示書への書き方：コンポーネント名 `KineticTitle`、props＝{lines: [{text, emphasis?: string[]}], startFrame, staggerFrames}。

## 技法5：EmphasisSlam（強調スラム＋ピル強調）
- 概要：通常字幕は地味に保ち、強調語句だけを別格のスタイルで「バンっと」叩きつける。または強調語に角丸カプセル（ピル）背景をフレームで出す。コントラストで強調をイベント化する。
- 元ネタ：中田敦彦のYouTube大学の強調テロップ「ドン」（太ゴシック＋グラデーション＋二重境界線、通常字幕との落差が設計の核）、Hormozi形式の番号ピル／キーワードピル。
- Remotion実装：A1/A2（フェード・spring）＋テキストスタイル定義のみ。ピルは角丸プレートのscaleX補間。
- 難易度：低
- 必要な入力：強調フレーズ、表示区間、スタイル指定
- 指示書への書き方：コンポーネント名 `EmphasisSlam`、props＝{text, startFrame, durationFrames, variant: 'slam' | 'pill'}。ユーザーのトーンでは slam の拡大率は控えめにし、色は1色まで。

## 技法6：RoughAnnotate（手描き注釈：マーカー／下線／丸囲み）
- 概要：「ここ重要」のマーカー引き、下線、丸囲み、囲みを手描き風に引いていく。教育・解説系トークの定番で、ユーザーの「言語化・仕組み解説」と相性が良い。
- 元ネタ：Premiere／AEの手描き注釈一般。Remotion公式に専用パッケージがある。
- Remotion実装：公式 `@remotion/rough-notation` の `<Highlight>` `<Underline>` `<Circle>` `<Box>` `<Bracket>` 等。`progress`（0〜1）をframeから駆動する設計で、フレーム駆動前提。roughness／bowingで手描き感を調整。
- 難易度：低
- 必要な入力：対象テキスト（対象語の位置）、種類、色、開始フレーム
- 指示書への書き方：コンポーネント名 `RoughAnnotate`、props＝{target, type: 'highlight'|'underline'|'circle'|'box', color, startFrame, durationFrames}。

## 技法7：AccumulatingPanel（蓄積するオーバーレイ）
- 概要：画面上部などに固定したパネルが、発話に同期して「埋まっていく」。リストの項目追加、格付け（ティア）の判定チップ配置、チェックリストのチェックなど。未完成のパネル自体が「埋まりきるまで見たい」というオープンループになる。
- 元ネタ：Ali AbdaalのShorts（ワンテイクのまま上部パネルが77秒で11回変容。ティア表にチップが埋まる／フレームワークの短文が積み上がる）。ユーザーの「格付け型」投稿とも直結する。
- Remotion実装：パネルは固定配置し、中身の各要素を出現フレーム付きデータで stagger 表示（spring）。ティア行・リスト行は汎用行コンポーネント化する。
- 難易度：中（パネル1つの設計が核。汎用Skillとしての費用対効果が高い）
- 必要な入力：項目リスト（各項目の出現タイミング、配置先の段／行、ラベル、任意で画像チップ）
- 指示書への書き方：コンポーネント名 `AccumulatingPanel`、props＝{layout: 'list'|'tier'|'checklist', items: [{label, atFrame, slot}], position}。

## 技法8：DrawOnDiagram（ドローオン図解）
- 概要：矢印・図形の輪郭・グラフの線が「描かれていく」図解アニメーション。線の先端にドットや矢印が追随する型も含む。仕組み・手順の解説に使う。
- 元ネタ：解説系動画の図解一般、Iman Gadzhiの「情報は出現でなく構築される」図解シーン（ピラミッドが段ごとに積み上がる等）。
- Remotion実装：公式 `@remotion/paths` の `evolvePath(progress, path)` で strokeDashoffset を駆動。図形生成は `@remotion/shapes`（Rect／Circle／Arrow／Pie等）。先端追随は `getPointAtLength`＋`getTangentAtLength`。段階構築（積み上げ）は要素ごとのstagger spring。
- 難易度：低〜中
- 必要な入力：SVGパス文字列または図形パラメータ、描画区間、段階の順序
- 指示書への書き方：コンポーネント名 `DrawOnDiagram`、props＝{elements: [{kind: 'path'|'shape'|'arrow', path?, atFrame, durationFrames}]}。

## 技法9：CountUpChart（カウントアップ数字＋グラフの伸び）
- 概要：「100日」「73%」などの数字が回って着地するカウントアップと、棒グラフが時間差で伸びて値ラベルが追いつくアニメーション。数字自体をアニメーション対象にする。
- 元ネタ：MrBeastの大きな数字・進捗マーカー、Iman Gadzhiのカウントアップ、リベ大のシミュレーショングラフ。
- Remotion実装：進捗を `interpolate`／spring で数値に写像し整形表示。棒は index 遅延付きspringで高さ・幅を駆動、折れ線はデータ点列→SVGパス化して技法8の evolvePath で描く、円は `<Pie>` の角度補間。サードパーティ製チャートライブラリの自前アニメーションはフレーム描画と競合するため使わない。
- 難易度：低〜中
- 必要な入力：データ配列（ラベル、値、色）、目標値・単位（カウントアップ時）
- 指示書への書き方：コンポーネント名 `CountUpChart`、props＝{kind: 'countup'|'bar'|'line'|'pie', data, startFrame, durationFrames, unit?}。

## 技法10：MovingTalkLayer（話者レイヤーの移動＋パンチズーム）
- 概要：話者の窓（長方形インセット／切り抜き）がカットごとに位置と大きさを変え、要所で画角がパンチインする画面構成系。話者レイヤーをテキストの後ろに回す「behind-text」もこの仲間（マスク前処理が必須）。
- 元ネタ：Shuto Yokoyama「理想の生き方」のインセット移動（※実物は切り抜きではなく角の柔らかい長方形インセット。ユーザーの改変版では切り抜き指定）、Michelle GiffordのFloating Talking Head、Heather VeeのText Behind Head（3層サンドイッチ）。
- Remotion実装：窓の中心座標と幅をシーン境界で interpolate（約6フレームのスライド＋スケール）。パンチインは映像ラッパーのscaleを数フレームで補間（1→1.08程度）。切り抜き・behind-textはRVM／rembgの前処理で透明素材・マスク動画を用意してから合成する（Remotion内では生成しない）。
- 難易度：低（インセット移動・ズーム）／中（切り抜き合成は前処理込み）
- 必要な入力：シーンごとの位置プリセット列、境界フレーム、（切り抜き時）前処理済み透明素材
- 指示書への書き方：コンポーネント名 `MovingTalkLayer`、props＝{presets: [{atFrame, preset, scale}], mode: 'inset'|'cutout'}。既存の実装例：`~/workspace/reel-teardown/DgMzluCykK1/Remotion指示書-ClaudeCode用-改変版.md`。

## 選定から外したもの（理由つき）
- キャラアニメ／場面アニメ／2.5Dパララックス・ドキュメンタリー（リベ大、要約チャンネル、MagnatesMedia系）：アセット制作とリグが本体で、Claude Code指示の部品にならない。まとめカード差し込みだけなら技法7で代替できる。
- 質感系（glass-word、fisheye、smoke exit）：Remotionでは近似止まりで再現性が低い。
- モーションブラー／フィルムグレイン／ライトリーク：公式パッケージ（`@remotion/motion-blur`、`@remotion/noise`、`@remotion/light-leaks`）で可能だが、トーク本編の技法というより質感の味付け。必要になったら指示書に1行で追加する程度でよい（モーションブラーは描画コストが samples 倍になるため部分適用のみ）。

## 参考ソース
- Remotion公式：captions（create-tiktok-style-captions）、paths（evolvePath）、rough-notation、media-utils（波形）、third-party制約ページ
- 公開コンポーネント：remotion-captioneer（14スタイル字幕）、remotion-video-templates（KineticText／LowerThirds）
- 実例：Graham Wilson DTv_1cEEuc6、Hormozi／MrBeast／Iman Gadzhi／Ali Abdaal のShorts形式、中田敦彦のYouTube大学、Malloy のオーブ扇状展開（フック用に応用可：spring stagger＋blur→sharp）
