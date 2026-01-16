import { type Component, Show, For, createSignal } from "solid-js";
import type { CompilationMessage } from "../../api/types";

interface ErrorPanelProps {
  errors: CompilationMessage[];
  warnings: CompilationMessage[];
}

const ChevronIcon: Component<{ expanded: boolean }> = (props) => (
  <svg
    xmlns="http://www.w3.org/2000/svg"
    class={`h-4 w-4 transition-transform ${props.expanded ? "rotate-90" : ""}`}
    fill="none"
    viewBox="0 0 24 24"
    stroke="currentColor"
  >
    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
  </svg>
);

const MessageItem: Component<{ message: CompilationMessage; type: "error" | "warning" }> = (props) => {
  const [expanded, setExpanded] = createSignal(false);
  const hasTraceback = () => !!props.message.traceback;

  return (
    <div class={`alert ${props.type === "error" ? "alert-error" : "alert-warning"} p-0 overflow-hidden block`}>
      <div
        class={`flex w-full items-start gap-2 p-3 ${hasTraceback() ? "cursor-pointer" : ""}`}
        onClick={() => hasTraceback() && setExpanded(!expanded())}
      >
        <Show when={hasTraceback()}>
          <ChevronIcon expanded={expanded()} />
        </Show>
        <div class="flex-1">
          <span class="font-bold">{props.type === "error" ? "Error" : "Warning"}:</span> {props.message.message}
          <Show when={props.message.location}>
            <span class="text-sm opacity-70 ml-2">
              ({props.message.location!.file}:{props.message.location!.line})
            </span>
          </Show>
        </div>
      </div>
      <Show when={expanded() && hasTraceback()}>
        <div class="w-full border-t border-current/20">
          <pre class="p-3 bg-base-300/50 text-xs overflow-x-auto w-full whitespace-pre-wrap m-0">
            {props.message.traceback}
          </pre>
        </div>
      </Show>
    </div>
  );
};

export const ErrorPanel: Component<ErrorPanelProps> = (props) => {
  const hasMessages = () =>
    props.errors.length > 0 || props.warnings.length > 0;

  return (
    <Show
      when={hasMessages()}
      fallback={
        <div class="flex items-center justify-center h-full text-base-content/50">
          No errors or warnings
        </div>
      }
    >
      <div class="p-4 space-y-2">
        <For each={props.errors}>
          {(error) => <MessageItem message={error} type="error" />}
        </For>
        <For each={props.warnings}>
          {(warning) => <MessageItem message={warning} type="warning" />}
        </For>
      </div>
    </Show>
  );
};