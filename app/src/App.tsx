import { createSignal } from "solid-js";
import { Header } from "./components/layout/Header";
import { SplitPane } from "./components/layout/SplitPane";
import { CodeEditor } from "./components/editor/CodeEditor";
import { OutputPanel } from "./components/output/OutputPanel";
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
    pipelineEnabled,
    setPipelineEnabled,
    selectedStages,
    setSelectedStages,
  } = useCompiler();

  const handleCompile = () => {
    compile(code());
  };

  return (
    <div class="flex flex-col h-full bg-base-300" data-theme="dark">
      <Header
        onCompile={handleCompile}
        isCompiling={isCompiling()}
        availableVersions={availableVersions}
        selectedVersion={selectedVersion}
        setSelectedVersion={setSelectedVersion}
        getVersionLabel={getVersionLabel}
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
  );
}

export default App;