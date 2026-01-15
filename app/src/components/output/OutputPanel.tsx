import { type Component, Show, createMemo } from "solid-js";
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
  const contract = createMemo(() => props.result?.contracts[0]);
  const errorCount = createMemo(
    () => (props.result?.errors.length ?? 0) + (props.error ? 1 : 0)
  );
  const warningCount = createMemo(() => props.result?.warnings.length ?? 0);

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
      <TabPanel tabs={tabs()} defaultTab="approval" />
    </Show>
  );
};