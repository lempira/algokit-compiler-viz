import { type Component, type Accessor, type Setter, Show, createSignal, createMemo } from "solid-js";
import type { PipelineStage, ContractPipeline } from "../../api/types";
import { PipelineTimeline } from "./PipelineTimeline";
import { StageDiffViewer } from "./StageDiffViewer";
import { MetricsComparison } from "./MetricsComparison";

interface PipelineExplorerProps {
  pipeline: ContractPipeline[];
  selectedStages: Accessor<[PipelineStage, PipelineStage] | null>;
  setSelectedStages: Setter<[PipelineStage, PipelineStage] | null>;
}

type ProgramType = "approval" | "clear";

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

  const handleStageClick = (stage: PipelineStage) => {
    const current = props.selectedStages();

    if (!current) {
      // First selection - select this stage and the next one (or same if last)
      const stageList = stages();
      const idx = stageList.findIndex(s => s.id === stage.id);
      const nextIdx = Math.min(idx + 1, stageList.length - 1);
      props.setSelectedStages([stage, stageList[nextIdx]]);
    } else if (current[0].id === stage.id) {
      // Clicked on left stage - deselect all
      props.setSelectedStages(null);
    } else {
      // Update right stage
      props.setSelectedStages([current[0], stage]);
    }
  };

  // Auto-select first two stages when stages change
  createMemo(() => {
    const stageList = stages();
    if (stageList.length >= 2 && !props.selectedStages()) {
      props.setSelectedStages([stageList[0], stageList[1]]);
    }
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
            {props.pipeline.map((contract, idx) => (
              <option value={idx}>{contract.name}</option>
            ))}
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
          Click a stage to select left, click another to compare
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
            />
          )}
        </Show>
      </div>
    </div>
  );
};