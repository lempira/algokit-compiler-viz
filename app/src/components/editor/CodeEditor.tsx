import { type Component, onMount, onCleanup, createEffect } from "solid-js";
import { EditorState, Compartment } from "@codemirror/state";
import { EditorView, basicSetup } from "codemirror";
import { python } from "@codemirror/lang-python";
import { javascript } from "@codemirror/lang-javascript";
import { oneDark } from "@codemirror/theme-one-dark";
import type { Language } from "../../api/types";

interface CodeEditorProps {
  value: string;
  onChange: (value: string) => void;
  readonly?: boolean;
  language?: Language;
}

function getLanguageExtension(lang: Language = "python") {
  return lang === "typescript" ? javascript({ typescript: true }) : python();
}

export const CodeEditor: Component<CodeEditorProps> = (props) => {
  let containerRef: HTMLDivElement | undefined;
  let view: EditorView | undefined;
  const languageCompartment = new Compartment();

  onMount(() => {
    const extensions = [
      basicSetup,
      languageCompartment.of(getLanguageExtension(props.language)),
      oneDark,
      EditorView.theme({
        "&": { height: "100%" },
        ".cm-scroller": { overflow: "auto" },
      }),
    ];

    if (!props.readonly) {
      extensions.push(
        EditorView.updateListener.of((update) => {
          if (update.docChanged) {
            props.onChange(update.state.doc.toString());
          }
        })
      );
    } else {
      extensions.push(EditorState.readOnly.of(true));
    }

    const state = EditorState.create({
      doc: props.value,
      extensions,
    });

    view = new EditorView({
      state,
      parent: containerRef!,
    });
  });

  onCleanup(() => view?.destroy());

  // Update document content when value prop changes externally
  createEffect(() => {
    const newValue = props.value;
    if (view && newValue !== view.state.doc.toString()) {
      view.dispatch({
        changes: {
          from: 0,
          to: view.state.doc.length,
          insert: newValue,
        },
      });
    }
  });

  // Switch language extension when language prop changes
  createEffect(() => {
    const lang = props.language;
    if (view) {
      view.dispatch({
        effects: languageCompartment.reconfigure(getLanguageExtension(lang)),
      });
    }
  });

  return <div ref={containerRef} class="h-full w-full" />;
};