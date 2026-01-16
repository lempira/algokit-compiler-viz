import { type Component, Show, createMemo, createSignal, createEffect } from "solid-js";
import { TabPanel } from "./TabPanel";
import { TealViewer } from "./TealViewer";
import { MetricsPanel } from "./MetricsPanel";
import { Arc56Panel } from "./Arc56Panel";
import { ErrorPanel } from "./ErrorPanel";
import type { CompileResponse } from "../../api/types";

interface OutputPanelProps {
  result: CompileResponse | null;
  error: string | null;
}

export const OutputPanel: Component<OutputPanelProps> = (props) => {
  const [activeTab, setActiveTab] = createSignal("approval");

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
      setActiveTab("approval");
    }
  });

  const tabs = createMemo(() => [
    {
      id: "approval",
      label: "Approval",
      content: (
        <TealViewer
          teal={contract()?.approval_program.teal}
          label="approval"
        />
      ),
    },
    {
      id: "clear",
      label: "Clear",
      content: (
        <TealViewer teal={contract()?.clear_program.teal} label="clear" />
      ),
    },
    {
      id: "metrics",
      label: "Metrics",
      content: (
        <MetricsPanel
          metrics={props.result?.metrics}
          approvalStats={contract()?.approval_program.stats}
          clearStats={contract()?.clear_program.stats}
        />
      ),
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
  ]);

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
          <div
            class="alert alert-error rounded-none cursor-pointer py-2"
            onClick={() => setActiveTab("errors")}
          >
            <svg xmlns="http://www.w3.org/2000/svg" class="stroke-current shrink-0 h-5 w-5" fill="none" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>Compilation failed with {errorCount()} error{errorCount() > 1 ? "s" : ""}</span>
          </div>
        </Show>
        <div class="flex-1 overflow-hidden">
          <TabPanel
            tabs={tabs()}
            activeTab={activeTab()}
            onTabChange={setActiveTab}
          />
        </div>
      </div>
    </Show>
  );
};