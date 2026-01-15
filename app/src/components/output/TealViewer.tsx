import { type Component, Show } from "solid-js";
import { CodeEditor } from "../editor/CodeEditor";

interface TealViewerProps {
  teal?: string;
  label: string;
}

export const TealViewer: Component<TealViewerProps> = (props) => {
  return (
    <Show
      when={props.teal}
      fallback={
        <div class="flex items-center justify-center h-full text-base-content/50">
          No {props.label} program available
        </div>
      }
    >
      <CodeEditor value={props.teal!} onChange={() => {}} readonly />
    </Show>
  );
};