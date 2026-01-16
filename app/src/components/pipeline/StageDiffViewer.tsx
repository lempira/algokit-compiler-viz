import { type Component } from "solid-js";
import type { PipelineStage } from "../../api/types";

interface StageDiffViewerProps {
  leftStage: PipelineStage;
  rightStage: PipelineStage;
}

const StagePanel: Component<{ stage: PipelineStage; side: "left" | "right" }> = (props) => {
  return (
    <div class="flex-1 flex flex-col min-w-0 overflow-hidden">
      <div class="flex items-center justify-between px-3 py-2 bg-base-300 border-b border-base-content/10">
        <span class="font-medium text-sm">{props.stage.name}</span>
        <span class="text-xs text-base-content/50">{props.stage.id}</span>
      </div>
      <div class="flex-1 overflow-auto">
        <pre class="p-3 text-xs font-mono whitespace-pre overflow-x-auto">{props.stage.content}</pre>
      </div>
    </div>
  );
};

export const StageDiffViewer: Component<StageDiffViewerProps> = (props) => {
  return (
    <div class="flex h-full divide-x divide-base-300">
      <StagePanel stage={props.leftStage} side="left" />
      <StagePanel stage={props.rightStage} side="right" />
    </div>
  );
};