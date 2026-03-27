import { type Component, type Accessor, type Setter, Show, For, createSignal, createMemo } from "solid-js";
import type { PipelineStage, ContractPipeline, StageCategory } from "../../api/types";
import { PipelineTimeline } from "./PipelineTimeline";
import { StageDiffViewer } from "./StageDiffViewer";
import { MetricsComparison } from "./MetricsComparison";

interface PipelineExplorerProps {
  pipeline: ContractPipeline[];
  selectedStages: Accessor<[PipelineStage, PipelineStage] | null>;
  setSelectedStages: Setter<[PipelineStage, PipelineStage] | null>;
}

type ProgramType = "approval" | "clear";

/** Map stage categories to format families for diffability */
function getFormatFamily(category: StageCategory): string {
  switch (category) {
    case "ssa":
    case "ssa_opt":
    case "array":
    case "slot":
    case "destructured":
      return "ir";
    case "mir":
      return "mir";
    case "teal":
      return "teal";
    case "awst":
      return "awst";
  }
}

/** Check if two stages are adjacent in the pipeline and share the same format */
function areDiffableStages(
  left: PipelineStage,
  right: PipelineStage,
  allStages: PipelineStage[]
): boolean {
  if (left.id === right.id) return false;
  if (getFormatFamily(left.category) !== getFormatFamily(right.category)) return false;

  const leftIdx = allStages.findIndex((s) => s.id === left.id);
  const rightIdx = allStages.findIndex((s) => s.id === right.id);
  if (leftIdx === -1 || rightIdx === -1) return false;

  return Math.abs(leftIdx - rightIdx) === 1;
}

export const PipelineExplorer: Component<PipelineExplorerProps> = (props) => {
  const [programType, setProgramType] = createSignal<ProgramType>("approval");
  const [contractIndex, setContractIndex] = createSignal(0);

  const currentContract = createMemo(() => props.pipeline[contractIndex()]);

  const stages = createMemo(() => {
    const contract = currentContract();
    if (!contract) return [];
    return programType() === "approval"
      ? contract.approval_stages
      : contract.clear_stages;
  });

  // Track if we're selecting left or right
  const [selectingRight, setSelectingRight] = createSignal(false);

  const handleStageClick = (stage: PipelineStage) => {
    const current = props.selectedStages();

    if (!current || !selectingRight()) {
      // Selecting left stage - set it and wait for right selection
      props.setSelectedStages([stage, stage]); // Temporarily show same stage
      setSelectingRight(true);
    } else {
      // Selecting right stage
      props.setSelectedStages([current[0], stage]);
      setSelectingRight(false);
    }
  };

  // Auto-select first two stages on initial load
  createMemo(() => {
    const stageList = stages();
    if (stageList.length >= 2 && !props.selectedStages()) {
      props.setSelectedStages([stageList[0], stageList[1]]);
      setSelectingRight(false);
    }
  });

  // Reset selection mode when stages change (e.g., switching approval/clear)
  createMemo(() => {
    stages(); // Track dependency
    setSelectingRight(false);
  });

  // Determine if the selected stages are diffable (adjacent + same format)
  const viewMode = createMemo<"diff" | "plain">(() => {
    const selected = props.selectedStages();
    if (!selected) return "plain";
    return areDiffableStages(selected[0], selected[1], stages()) ? "diff" : "plain";
  });

  return (
    <div class="h-full flex flex-col">
      {/* Controls bar */}
      <div class="flex items-center gap-4 px-4 py-2 bg-base-200 border-b border-base-300">
        <Show when={props.pipeline.length > 1}>
          <select
            class="select select-bordered select-sm"
            value={contractIndex()}
            onChange={(e) => setContractIndex(parseInt(e.target.value))}
          >
            <For each={props.pipeline}>
              {(contract, idx) => (
                <option value={idx()}>{contract.name}</option>
              )}
            </For>
          </select>
        </Show>

        <div class="tabs tabs-boxed tabs-sm">
          <button
            class={`tab ${programType() === "approval" ? "tab-active" : ""}`}
            onClick={() => setProgramType("approval")}
          >
            Approval
          </button>
          <button
            class={`tab ${programType() === "clear" ? "tab-active" : ""}`}
            onClick={() => setProgramType("clear")}
          >
            Clear
          </button>
        </div>

        <span class="text-xs text-base-content/50 ml-auto">
          {selectingRight()
            ? "Now click a stage for the RIGHT panel"
            : props.selectedStages()
              ? viewMode() === "diff" ? "Diff view" : "Plain view"
              : "Click a stage for the LEFT panel"}
        </span>
      </div>

      {/* Timeline */}
      <PipelineTimeline
        stages={stages()}
        selectedStages={props.selectedStages()}
        onStageClick={handleStageClick}
      />

      {/* Metrics comparison */}
      <Show when={props.selectedStages()}>
        {(selected) => (
          <MetricsComparison
            leftStage={selected()[0]}
            rightStage={selected()[1]}
          />
        )}
      </Show>

      {/* Diff viewer */}
      <div class="flex-1 overflow-hidden">
        <Show
          when={props.selectedStages()}
          fallback={
            <div class="flex items-center justify-center h-full text-base-content/50">
              Select stages from the timeline to compare
            </div>
          }
        >
          {(selected) => (
            <StageDiffViewer
              leftStage={selected()[0]}
              rightStage={selected()[1]}
              mode={viewMode()}
            />
          )}
        </Show>
      </div>
    </div>
  );
};