import { type Component, Show, For } from "solid-js";
import type { CompilationMessage } from "../../api/types";

interface ErrorPanelProps {
  errors: CompilationMessage[];
  warnings: CompilationMessage[];
}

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
          {(error) => (
            <div class="alert alert-error">
              <div>
                <span class="font-bold">Error:</span> {error.message}
                <Show when={error.location}>
                  <span class="text-sm opacity-70 ml-2">
                    ({error.location!.file}:{error.location!.line})
                  </span>
                </Show>
              </div>
            </div>
          )}
        </For>
        <For each={props.warnings}>
          {(warning) => (
            <div class="alert alert-warning">
              <div>
                <span class="font-bold">Warning:</span> {warning.message}
                <Show when={warning.location}>
                  <span class="text-sm opacity-70 ml-2">
                    ({warning.location!.file}:{warning.location!.line})
                  </span>
                </Show>
              </div>
            </div>
          )}
        </For>
      </div>
    </Show>
  );
};