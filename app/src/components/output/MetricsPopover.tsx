import { type Component, Show } from "solid-js";
import type { CompilationMetrics, ProgramStats } from "../../api/types";

interface MetricsPopoverProps {
  metrics?: CompilationMetrics;
  approvalStats?: ProgramStats;
  clearStats?: ProgramStats;
}

export const MetricsPopover: Component<MetricsPopoverProps> = (props) => {
  return (
    <div class="dropdown dropdown-end dropdown-bottom">
      <button
        tabIndex={0}
        aria-label="Compilation metrics"
        class="btn btn-ghost btn-xs gap-1 text-base-content/70 hover:text-base-content"
        disabled={!props.metrics}
      >
        <Show
          when={props.metrics}
          fallback={<span class="text-xs">No metrics</span>}
        >
          <span class="text-xs font-mono">
            {props.metrics!.compilation_time_seconds.toFixed(2)}s
          </span>
          <Show when={props.approvalStats}>
            <span class="text-base-content/40">|</span>
            <span class="text-xs font-mono">
              {props.approvalStats!.size_bytes}B {props.approvalStats!.op_count}ops
            </span>
          </Show>
          <svg
            xmlns="http://www.w3.org/2000/svg"
            class="h-3 w-3"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M19 9l-7 7-7-7"
            />
          </svg>
        </Show>
      </button>
      <div
        tabIndex={0}
        class="dropdown-content z-50 menu p-4 shadow-lg bg-base-100 border border-base-300 rounded-box w-64"
      >
        <h3 class="font-semibold text-sm mb-3 text-base-content">Metrics</h3>

        <Show when={props.metrics}>
          <div class="mb-3">
            <div class="flex justify-between text-sm">
              <span class="text-base-content/70">Compile Time</span>
              <span class="font-mono">
                {props.metrics!.compilation_time_seconds.toFixed(3)}s
              </span>
            </div>
          </div>
        </Show>

        <Show when={props.approvalStats}>
          <div class="mb-3">
            <div class="text-xs font-semibold text-base-content/50 uppercase tracking-wide mb-1">
              Approval Program
            </div>
            <div class="space-y-1">
              <div class="flex justify-between text-sm">
                <span class="text-base-content/70">Size</span>
                <span class="font-mono">{props.approvalStats!.size_bytes} B</span>
              </div>
              <div class="flex justify-between text-sm">
                <span class="text-base-content/70">Size (no comments)</span>
                <span class="font-mono">
                  {props.approvalStats!.size_bytes_no_comments} B
                </span>
              </div>
              <div class="flex justify-between text-sm">
                <span class="text-base-content/70">Operations</span>
                <span class="font-mono">{props.approvalStats!.op_count}</span>
              </div>
            </div>
          </div>
        </Show>

        <Show when={props.clearStats}>
          <div>
            <div class="text-xs font-semibold text-base-content/50 uppercase tracking-wide mb-1">
              Clear Program
            </div>
            <div class="space-y-1">
              <div class="flex justify-between text-sm">
                <span class="text-base-content/70">Size</span>
                <span class="font-mono">{props.clearStats!.size_bytes} B</span>
              </div>
              <div class="flex justify-between text-sm">
                <span class="text-base-content/70">Operations</span>
                <span class="font-mono">{props.clearStats!.op_count}</span>
              </div>
            </div>
          </div>
        </Show>
      </div>
    </div>
  );
};