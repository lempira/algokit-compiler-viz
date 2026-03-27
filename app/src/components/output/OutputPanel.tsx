import { type Component, type Accessor, type Setter, Show, createMemo, createSignal, createEffect } from "solid-js";
import { TabPanel } from "./TabPanel";
import { ProgramsPanel } from "./ProgramsPanel";
import { Arc56Panel } from "./Arc56Panel";
import { ErrorPanel } from "./ErrorPanel";
import { MetricsPopover } from "./MetricsPopover";
import { PipelineExplorer } from "../pipeline";
import type { CompileResponse, PipelineStage } from "../../api/types";

interface OutputPanelProps {
  result: CompileResponse | null;
  error: string | null;
  selectedStages: Accessor<[PipelineStage, PipelineStage] | null>;
  setSelectedStages: Setter<[PipelineStage, PipelineStage] | null>;
}

export const OutputPanel: Component<OutputPanelProps> = (props) => {
  const [activeTab, setActiveTab] = createSignal("programs");

  const contract = createMemo(() => props.result?.contracts[0]);
  const errorCount = createMemo(
    () => (props.result?.errors.length ?? 0) + (props.error ? 1 : 0)
  );
  const warningCount = createMemo(() => props.result?.warnings.length ?? 0);

  // Auto-switch to errors tab when compilation has errors
  createEffect(() => {
    if (errorCount() > 0 && props.result) {
      setActiveTab("errors");
    } else if (props.result && props.result.success) {
      setActiveTab("programs");
    }
  });

  const hasPipeline = createMemo(() => !!props.result?.pipeline?.length);

  const tabs = createMemo(() => {
    const baseTabs = [
      {
        id: "programs",
        label: "Programs",
        content: <ProgramsPanel contract={contract()} />,
      },
      {
        id: "arc56",
        label: "ARC-56",
        content: <Arc56Panel spec={contract()?.arc56_spec} />,
      },
      {
        id: "errors",
        label: "Errors",
        badge:
          errorCount() + warningCount() > 0
            ? errorCount() + warningCount()
            : undefined,
        content: (
          <ErrorPanel
            errors={[
              ...(props.result?.errors ?? []),
              ...(props.error
                ? [{ severity: "error" as const, message: props.error }]
                : []),
            ]}
            warnings={props.result?.warnings ?? []}
          />
        ),
      },
    ];

    if (hasPipeline()) {
      baseTabs.push({
        id: "pipeline",
        label: "Pipeline",
        badge: undefined,
        content: (
          <PipelineExplorer
            pipeline={props.result!.pipeline!}
            selectedStages={props.selectedStages}
            setSelectedStages={props.setSelectedStages}
          />
        ),
      });
    }

    return baseTabs;
  });

  const metricsHeader = () => (
    <MetricsPopover
      metrics={props.result?.metrics}
      approvalStats={contract()?.approval_program.stats}
      clearStats={contract()?.clear_program.stats}
    />
  );

  return (
    <Show
      when={props.result || props.error}
      fallback={
        <div class="flex items-center justify-center h-full text-base-content/50">
          Click Compile to see results
        </div>
      }
    >
      <div class="h-full flex flex-col">
        <Show when={errorCount() > 0}>
          <button
            class="alert alert-error rounded-none cursor-pointer py-2 w-full text-left"
            onClick={() => setActiveTab("errors")}
          >
            <svg xmlns="http://www.w3.org/2000/svg" class="stroke-current shrink-0 h-5 w-5" fill="none" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>Compilation failed with {errorCount()} error{errorCount() > 1 ? "s" : ""}</span>
          </button>
        </Show>
        <div class="flex-1 overflow-hidden">
          <TabPanel
            tabs={tabs()}
            activeTab={activeTab()}
            onTabChange={setActiveTab}
            headerRight={metricsHeader()}
          />
        </div>
      </div>
    </Show>
  );
};