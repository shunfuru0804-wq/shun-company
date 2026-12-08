import { Composition, staticFile } from "remotion";
import {
  CaptionedVideo,
  calculateCaptionedVideoMetadata,
  captionedVideoSchema,
} from "./CaptionedVideo";
import {
  calculateIdealLifeMetadata,
  FPS,
  IdealLifeReel,
} from "./IdealLifeReel";
import idealLifeConfig from "./IdealLifeReel/ideal-life.config.json";
import type { IdealLifeConfig } from "./IdealLifeReel/types";

// Each <Composition> is an entry in the sidebar!

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="IdealLifeReel"
        component={IdealLifeReel}
        calculateMetadata={calculateIdealLifeMetadata}
        width={1080}
        height={1920}
        fps={FPS}
        durationInFrames={1}
        defaultProps={{ config: idealLifeConfig as IdealLifeConfig }}
      />
      <Composition
        id="CaptionedVideo"
        component={CaptionedVideo}
        calculateMetadata={calculateCaptionedVideoMetadata}
        schema={captionedVideoSchema}
        width={1080}
        height={1920}
        defaultProps={{
          src: staticFile("sample-video.mp4"),
        }}
      />
    </>
  );
};
