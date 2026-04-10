import { createSignal, createEffect, ErrorBoundary } from "solid-js";
import { Header, SplitPane, ErrorFallback } from "./components/layout";
import { CodeEditor } from "./components/editor";
import { OutputPanel } from "./components/output";
import { useCompiler } from "./stores/compiler";
import { DEFAULT_CONTRACT } from "./templates/default";
import { DEFAULT_TS_CONTRACT } from "./templates/default-ts";
import type { Language } from "./api/types";

function App() {
  // Per-language code storage
  const codeByLanguage: Record<Language, string> = {
    python: DEFAULT_CONTRACT,
    typescript: DEFAULT_TS_CONTRACT,
  };

  const [code, setCode] = createSignal(DEFAULT_CONTRACT);

  const {
    isCompiling,
    result,
    error,
    compile,
    language,
    setLanguage,
    availableVersions,
    selectedVersion,
    setSelectedVersion,
    getVersionLabel,
    versionsLoading,
    tsMetadata,
    pipelineEnabled,
    setPipelineEnabled,
    selectedStages,
    setSelectedStages,
  } = useCompiler();

  // Track code changes for auto-detection and per-language storage
  const handleCodeChange = (newCode: string) => {
    setCode(newCode);
    codeByLanguage[language()] = newCode;
  };

  // When language changes, swap to the stored code for that language
  createEffect((prevLang: Language | undefined) => {
    const lang = language();
    if (prevLang !== undefined && prevLang !== lang) {
      setCode(codeByLanguage[lang]);
    }
    return lang;
  });

  const handleCompile = () => {
    compile(code());
  };

  return (
    <ErrorBoundary fallback={(err, reset) => <ErrorFallback error={err} reset={reset} />}>
      <div class="flex flex-col h-full bg-base-300" data-theme="dark">
        <Header
          onCompile={handleCompile}
          isCompiling={isCompiling()}
          availableVersions={availableVersions}
          selectedVersion={selectedVersion}
          setSelectedVersion={setSelectedVersion}
          getVersionLabel={getVersionLabel}
          versionsLoading={versionsLoading}
          pipelineEnabled={pipelineEnabled}
          setPipelineEnabled={setPipelineEnabled}
          language={language}
          setLanguage={setLanguage}
          tsMetadata={tsMetadata}
        />
        <div class="flex-1 overflow-hidden">
          <SplitPane
            left={
              <CodeEditor
                value={code()}
                onChange={handleCodeChange}
                language={language()}
              />
            }
            right={
              <OutputPanel
                result={result()}
                error={error()}
                selectedStages={selectedStages}
                setSelectedStages={setSelectedStages}
              />
            }
          />
        </div>
      </div>
    </ErrorBoundary>
  );
}

export default App;