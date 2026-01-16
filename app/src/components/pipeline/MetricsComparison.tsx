import { type Component, Show } from "solid-js";
import type { PipelineStage } from "../../api/types";

interface MetricsComparisonProps {
  leftStage: PipelineStage;
  rightStage: PipelineStage;
}

const formatDelta = (left: number, right: number): string => {
  const delta = right - left;
  if (delta === 0) return "0";
  return delta > 0 ? `+${delta}` : `${delta}`;
};

const getDeltaClass = (left: number, right: number): string => {
  const delta = right - left;
  if (delta === 0) return "text-base-content/70";
  return delta > 0 ? "text-error" : "text-success";
};

export const MetricsComparison: Component<MetricsComparisonProps> = (props) => {
  return (
    <div class="flex gap-6 px-4 py-2 bg-base-200 border-b border-base-300 text-sm">
      <div class="flex items-center gap-2">
        <span class="text-base-content/50">Lines:</span>
        <span>{props.leftStage.metrics.line_count}</span>
        <span class="text-base-content/30">→</span>
        <span>{props.rightStage.metrics.line_count}</span>
        <span class={getDeltaClass(props.leftStage.metrics.line_count, props.rightStage.metrics.line_count)}>
          ({formatDelta(props.leftStage.metrics.line_count, props.rightStage.metrics.line_count)})
        </span>
      </div>

      <Show when={props.leftStage.metrics.block_count != null && props.rightStage.metrics.block_count != null}>
        <div class="flex items-center gap-2">
          <span class="text-base-content/50">Blocks:</span>
          <span>{props.leftStage.metrics.block_count}</span>
          <span class="text-base-content/30">→</span>
          <span>{props.rightStage.metrics.block_count}</span>
          <span class={getDeltaClass(props.leftStage.metrics.block_count!, props.rightStage.metrics.block_count!)}>
            ({formatDelta(props.leftStage.metrics.block_count!, props.rightStage.metrics.block_count!)})
          </span>
        </div>
      </Show>

      <Show when={props.leftStage.metrics.op_count != null && props.rightStage.metrics.op_count != null}>
        <div class="flex items-center gap-2">
          <span class="text-base-content/50">Ops:</span>
          <span>{props.leftStage.metrics.op_count}</span>
          <span class="text-base-content/30">→</span>
          <span>{props.rightStage.metrics.op_count}</span>
          <span class={getDeltaClass(props.leftStage.metrics.op_count!, props.rightStage.metrics.op_count!)}>
            ({formatDelta(props.leftStage.metrics.op_count!, props.rightStage.metrics.op_count!)})
          </span>
        </div>
      </Show>

      <div class="flex items-center gap-2">
        <span class="text-base-content/50">Size:</span>
        <span>{(props.leftStage.metrics.size_bytes / 1024).toFixed(1)}KB</span>
        <span class="text-base-content/30">→</span>
        <span>{(props.rightStage.metrics.size_bytes / 1024).toFixed(1)}KB</span>
        <span class={getDeltaClass(props.leftStage.metrics.size_bytes, props.rightStage.metrics.size_bytes)}>
          ({formatDelta(props.leftStage.metrics.size_bytes, props.rightStage.metrics.size_bytes)} bytes)
        </span>
      </div>
    </div>
  );
};