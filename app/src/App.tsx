import { createSignal, ErrorBoundary } from "solid-js";
import { Header, SplitPane, ErrorFallback } from "./components/layout";
import { CodeEditor } from "./components/editor";
import { OutputPanel } from "./components/output";
import { useCompiler } from "./stores/compiler";
import { DEFAULT_CONTRACT } from "./templates/default";

function App() {
  const [code, setCode] = createSignal(DEFAULT_CONTRACT);
  const {
    isCompiling,
    result,
    error,
    compile,
    availableVersions,
    selectedVersion,
    setSelectedVersion,
    getVersionLabel,
    versionsLoading,
    pipelineEnabled,
    setPipelineEnabled,
    selectedStages,
    setSelectedStages,
  } = useCompiler();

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
        />
        <div class="flex-1 overflow-hidden">
          <SplitPane
            left={<CodeEditor value={code()} onChange={setCode} />}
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