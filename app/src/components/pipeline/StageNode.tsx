import { type Component } from "solid-js";
import type { PipelineStage, StageCategory } from "../../api/types";

interface StageNodeProps {
  stage: PipelineStage;
  selectionType: "left" | "right" | null;
  onClick: () => void;
}

const CATEGORY_COLORS: Record<StageCategory, string> = {
  awst: "bg-purple-500/20 border-purple-500",
  ssa: "bg-blue-500/20 border-blue-500",
  ssa_opt: "bg-cyan-500/20 border-cyan-500",
  array: "bg-green-500/20 border-green-500",
  slot: "bg-yellow-500/20 border-yellow-500",
  destructured: "bg-orange-500/20 border-orange-500",
  mir: "bg-red-500/20 border-red-500",
  teal: "bg-emerald-500/20 border-emerald-500",
};

const CATEGORY_ABBREV: Record<StageCategory, string> = {
  awst: "AWST",
  ssa: "SSA",
  ssa_opt: "OPT",
  array: "ARR",
  slot: "SLOT",
  destructured: "DST",
  mir: "MIR",
  teal: "TEAL",
};

export const StageNode: Component<StageNodeProps> = (props) => {
  const colorClass = () => CATEGORY_COLORS[props.stage.category];
  const abbrev = () => CATEGORY_ABBREV[props.stage.category];

  return (
    <button
      class={`
        w-14 h-14 rounded-lg flex flex-col items-center justify-center
        transition-all cursor-pointer border-2
        ${colorClass()}
        ${props.selectionType === "left" ? "ring-2 ring-info ring-offset-2 ring-offset-base-100" : ""}
        ${props.selectionType === "right" ? "ring-2 ring-success ring-offset-2 ring-offset-base-100" : ""}
        ${!props.selectionType ? "hover:opacity-80" : ""}
      `}
      onClick={props.onClick}
      title={`${props.stage.name}\n${props.stage.metrics.line_count} lines`}
      aria-label={`${props.stage.name}, ${props.stage.metrics.line_count} lines`}
    >
      <span class="text-xs font-mono font-bold">{abbrev()}</span>
      <span class="text-[10px] text-base-content/70">
        {props.stage.metrics.line_count}
      </span>
    </button>
  );
};