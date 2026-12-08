# IdealLifeReel（理想の生き方リール：切り抜きトーク＋B-roll）

作成：2026-12-07。コンポジション `IdealLifeReel`（1080×1920、30fps、尺はシーンの合計から自動計算）。
台本・素材・タイミングは `src/IdealLifeReel/ideal-life.config.json` の差し替えだけで変えられる。型は `src/IdealLifeReel/types.ts`。

## 全体の流れ（motion フォルダで実行）

1. トーク動画を1テイク撮る（縦型、正面、胸から上、通し撮り）→ `video/inbox/` に入れる
2. 1文ずつ撮り直した動画なら、使うテイクを `scripts/takes.json` に書いて `py scripts/cut-takes.py scripts/takes.json`（つないだ動画を作り、各シーンの長さと字幕も入る。この場合3は不要）
3. 通しの1テイクなら、切り抜きのあとに `py scripts/measure-timing.py` でタイミングを入れる
4. 切り抜き：`py scripts/make-cutout.py ../video/work/talk_edit.mp4 --scale 0.6`（通しの1テイクなら元の動画を指定）
5. 背景の素材：`node scripts/fetch-broll.mjs search` → 候補を見て `adopt`
6. 確認：`npm run dev`（Remotion Studio）でずれを直す
7. 書き出し：`npx remotion render IdealLifeReel out/ideal-life.mp4`

素材がまだ無いシーンは、灰色の「背景（仮）」「話者（仮）」で表示される。そのままでも書き出せる。

## (1) 切り抜きの前処理（scripts/make-cutout.py）

- やること：フレームを書き出す → 音声を `public/assets/talk/audio.wav` に分離 → rembg（u2net_human_seg）で1枚ずつ背景を抜く → 人物が入る範囲に切り詰めて、アルファ付きWebM（VP9）`public/assets/cutout/talk.webm` に書き出す → 設定ファイルの `cutout` と `audio` を書き換える
- 必要なもの：FFmpeg、`py -m pip install "rembg[cpu]"`（初回にモデル約170MBを自動でダウンロード）
- 時間の目安：パソコンのCPUで、20秒の動画なら数分〜10分ほど。試しに回すときは `--scale 0.5`
- 白フチと影はRemotion側で付ける（SVGフィルターで約7pxの白フチ＋柔らかい影）
- 撮影のコツ：無地の壁の前で撮ると、切り抜きがきれいになる。背景に物やポスターがあると、一緒に残ることがある
- 指示書ではRobust Video Mattingが推奨だったが、PyTorchのインストールとGitHub上のコードの実行が必要になるため、rembgにした。仕上がりが足りなければ、RVMへの切り替えを検討する

## (2) 音声のタイミング（scripts/measure-timing.py）

- faster-whisperで1文字ごとの時刻を取り、台本の各文の文字数の比率で区切りを決めて、各シーンの `durationSec` を入れる
- 最初の声の0.1秒前を `audio.startSec` と `cutout.startSec` に入れる（冒頭の無音を飛ばす。2つは必ず同じ値にする）
- 目安なので、Studioで見て、ずれたシーンの `durationSec` を手で直す。字幕と口の動きが合っていればOK

## (3) 背景の素材（scripts/fetch-broll.mjs）

- 取得先：Pixabay Videos（Pixabay Content License。商用利用可、クレジット不要 https://pixabay.com/service/license-summary/ ）
  - Pexels（Pexels License https://www.pexels.com/license/ ）にも対応。ただし2026-12-07時点で、Pexelsは新しいAPIキーの発行を一時停止していた
  - `PIXABAY_API_KEY` があればPixabay、なければ `PEXELS_API_KEY` でPexelsを使う
- 最初に一度だけ、SHUNが https://pixabay.com/ に無料登録し、https://pixabay.com/api/docs/ に表示されるAPIキーを取る
- 候補を探す：`$env:PIXABAY_API_KEY="（キー）"; node scripts/fetch-broll.mjs search`
  - 枠（collage1〜4、scene2〜9）ごとに縦型の候補を2〜4本探し、サムネイルを `public/assets/broll/candidates/<枠>/` に保存する
  - 出典、作者、解像度、尺を `public/assets/broll/candidates.md` に記録する
  - 動画そのものは、容量を節約するため、本採用の1本だけ落とす
- 本採用：`node scripts/fetch-broll.mjs adopt scene2 1`（scene2の1番を採用）。動画を `public/assets/broll/scene2.mp4` に保存し、設定ファイルも書き換える。collage1〜4は、冒頭と締めの両方の4分割に入る
- 検索キーワードは `scripts/broll-plan.json` で変えられる
- 人の顔が大きく映る素材は採用しない（後ろ姿、手元、景色はOK）。意味の取り方で迷うシーンは、候補を見せてSHUNが決める
- 生成AI画像を使うとき：縦型9:16の写真調で作り、`public/assets/broll/sceneN.jpg` に置き、設定の `background` を `{ "type": "image", "src": "assets/broll/sceneN.jpg" }` にする（ゆっくりズーム／パンが自動で付く）。使ったプロンプトは `candidates.md` に書く

## 設定の主な項目

| 項目 | 中身 |
|---|---|
| `title` | 冒頭のタイトル帯（最初のシーンだけ表示） |
| `scenes[].text` | 字幕の文 |
| `scenes[].durationSec` | シーンの長さ（秒） |
| `scenes[].background` | `video` / `image` / `placeholder` / `collage`（4つ） |
| `scenes[].cutout.position` | center、topRight、topLeft、topCenter、centerRight、rightCenter |
| `scenes[].cutout.heightRatio` | 切り抜きの高さ（画面の高さに対する割合）。省略時は center 0.38、ほかは 0.30 |
| `bgm` | `{ "src": "assets/bgm.mp3", "volume": 0.12 }`。商用利用できる音源だけ使う |

## 注意

- 元動画（Shuto Yokoyama）の映像、音声、BGMは使わない。借りるのは編集の形だけ
- フォントは Noto Sans JP（Google Fonts、商用利用可）
- 素材（mp4、webm、wav、jpg、png）はGitHubに上がらない。`candidates.md` だけ上がる

## (4) CapCutで背景と本人を別々に編集する（2026-12-07追加）

`node scripts/render-all.mjs <名前>` で、完成版と3つの層を `video/output/` に書き出す。
OneDriveのフォルダに直接書き出すと失敗することがあるので、スクリプトは一時フォルダに書き出してからコピーする。

| ファイル | 中身 | 音声 |
|---|---|---|
| `<名前>.mp4` | 完成版 | あり |
| `<名前>_1背景.mp4` | 背景だけ | なし |
| `<名前>_2本人_GB.mp4` | 本人の切り抜きだけ（白フチ付き）。背景は緑 | あり |
| `<名前>_3文字_GB.mp4` | タイトル帯と字幕だけ。背景は緑 | なし |

CapCutでの重ね方：
1. `_1背景` をメインのトラックに置く
2. `_2本人_GB` を上のトラック（オーバーレイ）に重ね、「切り抜き」→「クロマキー」で緑を選んで抜く
3. `_3文字_GB` をさらに上に重ね、同じくクロマキーで緑を抜く
4. 3本とも頭をそろえる（長さはすべて同じ）。あとは本人の位置や大きさ、背景の差し替えを自由に変えられる

- 本人の層には影を付けていない（緑を抜いたときに影が汚く残るため）。完成版には影が付いている
- 1つの層だけ書き出し直すとき：`node scripts/render-all.mjs <名前> cutout`（full / bg / cutout / text から選ぶ）
- 白フチの太さ：`py scripts/make-cutout.py ../video/work/talk_edit.mp4 --reuse --outline 3`（0でなし。v3は3）
- 背景のズーム：設定の `backgroundZoom`（false で止める。v3は false）
