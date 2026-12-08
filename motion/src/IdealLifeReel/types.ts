// 理想の生き方リール（IdealLifeReel）の設定データの型
// 台本・素材・タイミングは ideal-life.config.json の差し替えだけで変えられる

/** 背景1枚分の素材。動画、静止画（Ken Burnsで動かす）、仮置き（素材がまだ無いとき）のどれか */
export type Media =
  | { type: "video"; src: string } // public/ からのパス（例：assets/broll/scene2.mp4）
  | { type: "image"; src: string } // 生成AI画像など。ゆっくりズーム／パンを付けて動画化する
  | { type: "placeholder"; label: string; color?: string };

/** シーンの背景。1枚、または2×2の4分割コラージュ */
export type Background = Media | { type: "collage"; items: [Media, Media, Media, Media] };

/** 切り抜き（話者）の位置プリセット */
export type CutoutPosition =
  | "center"
  | "topRight"
  | "topLeft"
  | "topCenter"
  | "centerRight"
  | "rightCenter";

export type Scene = {
  /** 字幕に出す文（話す言葉） */
  text: string;
  /** このシーンの長さ（秒）。scripts/measure-timing.py が音声から入れる */
  durationSec: number;
  background: Background;
  cutout: {
    position: CutoutPosition;
    /** 切り抜きの高さ（画面の高さに対する割合）。省略時はプリセットの値 */
    heightRatio?: number;
  };
};

export type IdealLifeConfig = {
  /** 冒頭のタイトル帯 */
  title: string;
  /** 静止画の背景にゆっくりズーム／パンを付けるか（省略時 true） */
  backgroundZoom?: boolean;
  /** マスター音声（トーク動画から分離した音声）。null なら無音 */
  audio: { src: string; startSec: number } | null;
  /** 切り抜き動画（アルファ付きWebM）。null なら仮のシルエットを出す */
  cutout: { src: string; startSec: number; outlineBaked?: boolean } | null;
  /** BGM（任意） */
  bgm: { src: string; volume: number } | null;
  scenes: Scene[];
};
