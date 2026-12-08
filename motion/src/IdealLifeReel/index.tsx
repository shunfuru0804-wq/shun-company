import { loadFont } from "@remotion/google-fonts/NotoSansJP";
import React from "react";
import {
  AbsoluteFill,
  Audio,
  CalculateMetadataFunction,
  Easing,
  Img,
  interpolate,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import type {
  Background,
  CutoutPosition,
  IdealLifeConfig,
  Media,
  Scene,
} from "./types";

const { fontFamily } = loadFont("normal", {
  weights: ["500", "900"],
  ignoreTooManyRequestsWarning: true,
});

export const FPS = 30;
const MOVE_FRAMES = 6; // 切り抜きの移動にかける長さ
const SUB_FADE = 5; // 字幕のフェード
const TITLE_FADE = 6; // タイトル帯のフェード

/**
 * layers：書き出す層を選ぶ（CapCutで背景・本人・文字を別々に編集するため）
 *   省略時はすべて。matte は背景を出さないときの地の色（グリーンバックなら "#00ff00"）
 */
export type IdealLifeReelProps = {
  config: IdealLifeConfig;
  layers?: {
    background?: boolean;
    cutout?: boolean;
    text?: boolean;
    audio?: boolean;
  };
  matte?: string;
};

/** シーンごとの開始フレームと長さ */
const sceneFrames = (scenes: Scene[], fps: number) => {
  let from = 0;
  return scenes.map((s) => {
    const duration = Math.max(1, Math.round(s.durationSec * fps));
    const r = { from, duration };
    from += duration;
    return r;
  });
};

export const calculateIdealLifeMetadata: CalculateMetadataFunction<
  IdealLifeReelProps
> = ({ props }) => {
  const frames = sceneFrames(props.config.scenes, FPS);
  const last = frames[frames.length - 1];
  return { durationInFrames: last.from + last.duration, fps: FPS };
};

// ---------- 背景 ----------

const MediaView: React.FC<{
  media: Media;
  durationInFrames: number;
  zoom: boolean;
}> = ({ media, durationInFrames, zoom }) => {
  const frame = useCurrentFrame();
  const cover: React.CSSProperties = {
    width: "100%",
    height: "100%",
    objectFit: "cover",
  };
  if (media.type === "video") {
    return <OffthreadVideo src={staticFile(media.src)} muted style={cover} />;
  }
  if (media.type === "image" && !zoom) {
    return <Img src={staticFile(media.src)} style={cover} />;
  }
  if (media.type === "image") {
    // Ken Burns：シーンの長さでゆっくりズームしながら少し横に流す
    const p = interpolate(frame, [0, durationInFrames], [0, 1], {
      extrapolateRight: "clamp",
    });
    return (
      <AbsoluteFill style={{ overflow: "hidden" }}>
        <Img
          src={staticFile(media.src)}
          style={{
            ...cover,
            transform: `scale(${1.05 + 0.1 * p}) translateX(${-1.5 + 3 * p}%)`,
          }}
        />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill
      style={{
        backgroundColor: media.color ?? "#2f3a45",
        justifyContent: "center",
        alignItems: "center",
      }}
    >
      <div
        style={{
          fontFamily,
          color: "rgba(255,255,255,0.55)",
          fontSize: 38,
          fontWeight: 500,
          textAlign: "center",
          padding: 20,
        }}
      >
        背景（仮）
        <br />
        {media.label}
      </div>
    </AbsoluteFill>
  );
};

const BackgroundView: React.FC<{
  background: Background;
  durationInFrames: number;
  zoom: boolean;
}> = ({ background, durationInFrames, zoom }) => {
  if (background.type === "collage") {
    // 2×2、各540×960、すき間なし
    return (
      <AbsoluteFill style={{ flexDirection: "row", flexWrap: "wrap" }}>
        {background.items.map((m, i) => (
          <div
            key={i}
            style={{
              width: "50%",
              height: "50%",
              position: "relative",
              overflow: "hidden",
            }}
          >
            <MediaView
              media={m}
              durationInFrames={durationInFrames}
              zoom={zoom}
            />
          </div>
        ))}
      </AbsoluteFill>
    );
  }
  return (
    <MediaView
      media={background}
      durationInFrames={durationInFrames}
      zoom={zoom}
    />
  );
};

// ---------- 切り抜き（話者） ----------

/** 位置プリセット：切り抜きの中心（画面に対する割合）と高さ */
const PRESETS: Record<CutoutPosition, { x: number; y: number; h: number }> = {
  center: { x: 0.5, y: 0.6, h: 0.38 },
  topRight: { x: 0.7, y: 0.25, h: 0.3 },
  topLeft: { x: 0.3, y: 0.25, h: 0.3 },
  topCenter: { x: 0.5, y: 0.24, h: 0.3 },
  centerRight: { x: 0.7, y: 0.48, h: 0.3 },
  rightCenter: { x: 0.7, y: 0.58, h: 0.3 },
};

const placement = (s: Scene) => {
  const p = PRESETS[s.cutout.position];
  return { x: p.x, y: p.y, h: s.cutout.heightRatio ?? p.h };
};

// 白フチ：アルファを約7px膨張させた白いシルエットを本体の背後に重ねる（SVGフィルター）
// drop-shadow を重ねる方式は影どうしが積み重なって太くなるため使わない
const OUTLINE = 7;
const OUTLINE_ID = "cutout-white-outline";
const OutlineFilterDef: React.FC = () => (
  <svg width={0} height={0} style={{ position: "absolute" }}>
    <filter id={OUTLINE_ID} x="-10%" y="-10%" width="120%" height="120%">
      <feMorphology
        in="SourceAlpha"
        operator="dilate"
        radius={OUTLINE}
        result="d"
      />
      <feFlood floodColor="#fff" />
      <feComposite in2="d" operator="in" result="o" />
      <feMerge>
        <feMergeNode in="o" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
  </svg>
);
const outlineFilter = `url(#${OUTLINE_ID}) drop-shadow(0 14px 22px rgba(0,0,0,0.35))`;

const Cutout: React.FC<{ config: IdealLifeConfig; shadow: boolean }> = ({
  config,
  shadow,
}) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const frames = sceneFrames(config.scenes, fps);

  let i = frames.findIndex((f) => frame < f.from + f.duration);
  if (i === -1) i = frames.length - 1;
  const cur = placement(config.scenes[i]);
  const prev = i > 0 ? placement(config.scenes[i - 1]) : cur;
  const t = interpolate(frame - frames[i].from, [0, MOVE_FRAMES], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const x = (prev.x + (cur.x - prev.x) * t) * width;
  const y = (prev.y + (cur.y - prev.y) * t) * height;
  const h = (prev.h + (cur.h - prev.h) * t) * height;

  const box: React.CSSProperties = {
    position: "absolute",
    left: x,
    top: y,
    height: h,
    transform: "translate(-50%, -50%)",
    // 白フチを前処理で焼き込んだ動画なら、重いSVGフィルターは使わず影だけ付ける
    // グリーンバックで書き出すときは影を付けない（クロマキーで影が汚く残るため）
    filter: config.cutout?.outlineBaked
      ? shadow
        ? "drop-shadow(0 14px 22px rgba(0,0,0,0.35))"
        : undefined
      : outlineFilter,
  };

  if (!config.cutout) {
    // 切り抜き動画がまだ無いときの仮のシルエット
    return (
      <div style={box}>
        <div
          style={{
            height: "100%",
            aspectRatio: "3 / 4",
            borderRadius: "45% 45% 12% 12%",
            backgroundColor: "#8a8f96",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: "#fff",
            fontFamily,
            fontSize: 30,
            fontWeight: 500,
          }}
        >
          話者（仮）
        </div>
      </div>
    );
  }

  // 全編通しで1本を再生（シーンの切り替えで途切れない）
  return (
    <div style={box}>
      <OffthreadVideo
        src={staticFile(config.cutout.src)}
        transparent
        muted
        trimBefore={Math.round(config.cutout.startSec * fps)}
        style={{ height: "100%", width: "auto", display: "block" }}
      />
    </div>
  );
};

// ---------- 文字 ----------

const TitleBand: React.FC<{ title: string }> = ({ title }) => {
  const frame = useCurrentFrame();
  const { height } = useVideoConfig();
  const opacity = interpolate(frame, [0, TITLE_FADE], [0, 1], {
    extrapolateRight: "clamp",
  });
  return (
    <div
      style={{
        position: "absolute",
        left: "4%",
        right: "4%",
        top: height * 0.31,
        height: 100,
        backgroundColor: "#fff",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        opacity,
        fontFamily,
        fontWeight: 900,
        fontSize: 56,
        color: "#000",
        whiteSpace: "nowrap",
      }}
    >
      {title}
    </div>
  );
};

const Subtitle: React.FC<{ text: string; durationInFrames: number }> = ({
  text,
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(
    frame,
    [0, SUB_FADE, durationInFrames - SUB_FADE, durationInFrames],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center" }}>
      <div
        style={{
          maxWidth: "84%",
          marginBottom: "16%",
          textAlign: "center",
          fontFamily,
          fontWeight: 900,
          fontSize: 40,
          lineHeight: 1.4,
          color: "#fff",
          // 明るい背景でも読めるように、細い縁取り＋やわらかい影
          textShadow:
            "0 0 3px rgba(0,0,0,0.9), 0 0 3px rgba(0,0,0,0.9), 0 2px 8px rgba(0,0,0,0.7)",
          // 改行は設定の text に「\n」を入れて指定できる。自動の折り返しは行の長さをそろえる
          whiteSpace: "pre-line",
          textWrap: "balance",
          wordBreak: "keep-all",
          opacity,
        }}
      >
        {text}
      </div>
    </AbsoluteFill>
  );
};

// ---------- 本体 ----------

export const IdealLifeReel: React.FC<IdealLifeReelProps> = ({
  config,
  layers,
  matte,
}) => {
  const { fps } = useVideoConfig();
  const frames = sceneFrames(config.scenes, fps);
  const show = {
    background: layers?.background ?? true,
    cutout: layers?.cutout ?? true,
    text: layers?.text ?? true,
    audio: layers?.audio ?? true,
  };
  const zoom = config.backgroundZoom ?? true;

  return (
    <AbsoluteFill
      style={{ backgroundColor: show.background ? "#000" : (matte ?? "#000") }}
    >
      {/* 背景：シーンごとにハードカット */}
      {show.background &&
        config.scenes.map((s, i) => (
          <Sequence
            key={`bg${i}`}
            from={frames[i].from}
            durationInFrames={frames[i].duration}
          >
            <BackgroundView
              background={s.background}
              durationInFrames={frames[i].duration}
              zoom={zoom}
            />
          </Sequence>
        ))}

      {/* タイトル帯：冒頭のシーンだけ */}
      {show.text ? (
        <Sequence from={0} durationInFrames={frames[0].duration}>
          <TitleBand title={config.title} />
        </Sequence>
      ) : null}

      <OutlineFilterDef />
      {show.cutout ? <Cutout config={config} shadow={show.background} /> : null}

      {show.text &&
        config.scenes.map((s, i) => (
          <Sequence
            key={`sub${i}`}
            from={frames[i].from}
            durationInFrames={frames[i].duration}
          >
            <Subtitle text={s.text} durationInFrames={frames[i].duration} />
          </Sequence>
        ))}

      {show.audio && config.audio ? (
        <Audio
          src={staticFile(config.audio.src)}
          trimBefore={Math.round(config.audio.startSec * fps)}
        />
      ) : null}
      {show.audio && config.bgm ? (
        <Audio
          src={staticFile(config.bgm.src)}
          volume={config.bgm.volume}
          loop
        />
      ) : null}
    </AbsoluteFill>
  );
};
