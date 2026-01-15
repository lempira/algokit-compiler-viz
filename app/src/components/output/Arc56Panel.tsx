import { type Component, Show } from "solid-js";

interface Arc56PanelProps {
  spec?: Record<string, unknown>;
}

export const Arc56Panel: Component<Arc56PanelProps> = (props) => {
  return (
    <Show
      when={props.spec}
      fallback={
        <div class="flex items-center justify-center h-full text-base-content/50">
          No ARC-56 spec available
        </div>
      }
    >
      <pre class="p-4 text-sm overflow-auto h-full">
        {JSON.stringify(props.spec, null, 2)}
      </pre>
    </Show>
  );
};