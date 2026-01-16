import { type Component, For, createMemo } from "solid-js";
import type { PipelineStage, StageCategory } from "../../api/types";
import { StageNode } from "./StageNode";

interface PipelineTimelineProps {
  stages: PipelineStage[];
  selectedStages: [PipelineStage, PipelineStage] | null;
  onStageClick: (stage: PipelineStage) => void;
}

interface StageGroup {
  category: StageCategory;
  label: string;
  stages: PipelineStage[];
}

const CATEGORY_LABELS: Record<StageCategory, string> = {
  awst: "AWST",
  ssa: "SSA",
  ssa_opt: "Optimizations",
  array: "Array",
  slot: "Slot",
  destructured: "Destructured",
  mir: "MIR",
  teal: "TEAL",
};

export const PipelineTimeline: Component<PipelineTimelineProps> = (props) => {
  const groupedStages = createMemo(() => {
    const groups: StageGroup[] = [];
    let currentGroup: StageGroup | null = null;

    for (const stage of props.stages) {
      if (!currentGroup || currentGroup.category !== stage.category) {
        currentGroup = {
          category: stage.category,
          label: CATEGORY_LABELS[stage.category],
          stages: [],
        };
        groups.push(currentGroup);
      }
      currentGroup.stages.push(stage);
    }

    return groups;
  });

  const getSelectionType = (stage: PipelineStage): "left" | "right" | null => {
    if (!props.selectedStages) return null;
    if (props.selectedStages[0].id === stage.id) return "left";
    if (props.selectedStages[1].id === stage.id) return "right";
    return null;
  };

  return (
    <div class="flex items-center gap-4 p-4 overflow-x-auto bg-base-200 border-b border-base-300">
      <For each={groupedStages()}>
        {(group) => (
          <div class="flex flex-col gap-1">
            <span class="text-xs text-base-content/50 font-medium px-1">
              {group.label}
            </span>
            <div class="flex gap-1">
              <For each={group.stages}>
                {(stage) => (
                  <StageNode
                    stage={stage}
                    selectionType={getSelectionType(stage)}
                    onClick={() => props.onStageClick(stage)}
                  />
                )}
              </For>
            </div>
          </div>
        )}
      </For>
    </div>
  );
};