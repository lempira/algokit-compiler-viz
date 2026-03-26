import { type Component, onMount, onCleanup, createEffect, Show } from "solid-js";
import { EditorState } from "@codemirror/state";
import { EditorView, lineNumbers } from "@codemirror/view";
import { MergeView } from "@codemirror/merge";
import { oneDark } from "@codemirror/theme-one-dark";
import type { PipelineStage } from "../../api/types";

interface StageDiffViewerProps {
  leftStage: PipelineStage;
  rightStage: PipelineStage;
  mode: "diff" | "plain";
}

const diffTheme = EditorView.theme({
  // Diff highlight colors
  ".cm-changedLine": { backgroundColor: "rgba(255, 255, 255, 0.04)" },
  ".cm-deletedChunk": { backgroundColor: "rgba(239, 68, 68, 0.15)" },
  ".cm-insertedChunk": { backgroundColor: "rgba(34, 197, 94, 0.15)" },
  ".cm-changedText": { backgroundColor: "rgba(250, 204, 21, 0.2)" },
  ".cm-deletedText": { backgroundColor: "rgba(239, 68, 68, 0.3)" },
  ".cm-insertedText": { backgroundColor: "rgba(34, 197, 94, 0.3)" },
});

const sharedExtensions = [
  EditorState.readOnly.of(true),
  oneDark,
  lineNumbers(),
  diffTheme,
];

const StageHeader: Component<{ stage: PipelineStage }> = (props) => (
  <div class="flex items-center justify-between px-3 py-2 bg-base-300 border-b border-base-content/10">
    <span class="font-medium text-sm">{props.stage.name}</span>
    <span class="text-xs text-base-content/50">{props.stage.id}</span>
  </div>
);

const DiffViewer: Component<{ leftStage: PipelineStage; rightStage: PipelineStage }> = (props) => {
  let containerRef: HTMLDivElement | undefined;
  let mergeView: MergeView | undefined;

  onMount(() => {
    mergeView = new MergeView({
      a: {
        doc: props.leftStage.content,
        extensions: sharedExtensions,
      },
      b: {
        doc: props.rightStage.content,
        extensions: sharedExtensions,
      },
      parent: containerRef!,
      gutter: true,
      highlightChanges: true,
    });

    // The MergeView root (.cm-mergeView) has overflowY: auto by default.
    // It just needs a constrained height so it becomes the scroll container.
    // The individual editors expand to full content height (baseTheme uses !important).
    mergeView.dom.style.height = "100%";
  });

  onCleanup(() => mergeView?.destroy());

  createEffect(() => {
    if (!mergeView) return;
    const leftContent = props.leftStage.content;
    const rightContent = props.rightStage.content;

    const aDoc = mergeView.a.state.doc.toString();
    const bDoc = mergeView.b.state.doc.toString();

    if (leftContent !== aDoc) {
      mergeView.a.dispatch({
        changes: { from: 0, to: mergeView.a.state.doc.length, insert: leftContent },
      });
    }
    if (rightContent !== bDoc) {
      mergeView.b.dispatch({
        changes: { from: 0, to: mergeView.b.state.doc.length, insert: rightContent },
      });
    }
  });

  return <div ref={containerRef} class="h-full w-full" />;
};

const PlainPanel: Component<{ stage: PipelineStage }> = (props) => (
  <div class="flex-1 flex flex-col min-w-0 overflow-hidden">
    <StageHeader stage={props.stage} />
    <div class="flex-1 overflow-auto">
      <pre class="p-3 text-xs font-mono whitespace-pre overflow-x-auto">{props.stage.content}</pre>
    </div>
  </div>
);

export const StageDiffViewer: Component<StageDiffViewerProps> = (props) => {
  return (
    <Show
      when={props.mode === "diff"}
      fallback={
        <div class="flex h-full divide-x divide-base-300">
          <PlainPanel stage={props.leftStage} />
          <PlainPanel stage={props.rightStage} />
        </div>
      }
    >
      <div class="flex flex-col h-full">
        <div class="flex divide-x divide-base-300">
          <div class="flex-1"><StageHeader stage={props.leftStage} /></div>
          <div class="flex-1"><StageHeader stage={props.rightStage} /></div>
        </div>
        <div class="flex-1 overflow-hidden">
          <DiffViewer leftStage={props.leftStage} rightStage={props.rightStage} />
        </div>
      </div>
    </Show>
  );
};