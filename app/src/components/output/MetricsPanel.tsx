import { type Component, Show, For } from "solid-js";
import type { CompilationMetrics, ProgramStats } from "../../api/types";

interface MetricsPanelProps {
  metrics?: CompilationMetrics;
  approvalStats?: ProgramStats;
  clearStats?: ProgramStats;
}

interface MetricCardProps {
  label: string;
  value: string;
}

const MetricCard: Component<MetricCardProps> = (props) => (
  <div class="bg-base-200 p-4 rounded-lg">
    <p class="text-sm text-base-content/70">{props.label}</p>
    <p class="text-xl font-bold">{props.value}</p>
  </div>
);

export const MetricsPanel: Component<MetricsPanelProps> = (props) => {
  const metrics = () => {
    const items: { label: string; value: string }[] = [];

    if (props.metrics) {
      items.push({
        label: "Compilation Time",
        value: `${props.metrics.compilation_time_seconds.toFixed(3)}s`,
      });
    }

    if (props.approvalStats) {
      items.push({
        label: "Approval Size",
        value: `${props.approvalStats.size_bytes} bytes`,
      });
      items.push({
        label: "Approval Size (no comments)",
        value: `${props.approvalStats.size_bytes_no_comments} bytes`,
      });
      items.push({
        label: "Approval Ops",
        value: `${props.approvalStats.op_count}`,
      });
    }

    if (props.clearStats) {
      items.push({
        label: "Clear Size",
        value: `${props.clearStats.size_bytes} bytes`,
      });
      items.push({
        label: "Clear Ops",
        value: `${props.clearStats.op_count}`,
      });
    }

    return items;
  };

  return (
    <Show
      when={props.metrics}
      fallback={
        <div class="flex items-center justify-center h-full text-base-content/50">
          Compile to see metrics
        </div>
      }
    >
      <div class="p-4 grid grid-cols-2 md:grid-cols-3 gap-4">
        <For each={metrics()}>
          {(metric) => <MetricCard label={metric.label} value={metric.value} />}
        </For>
      </div>
    </Show>
  );
};