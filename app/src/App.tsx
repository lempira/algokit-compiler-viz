import { createSignal } from "solid-js";
import { Header } from "./components/layout/Header";
import { SplitPane } from "./components/layout/SplitPane";
import { CodeEditor } from "./components/editor/CodeEditor";
import { OutputPanel } from "./components/output/OutputPanel";
import { useCompiler } from "./stores/compiler";

const DEFAULT_CODE = `from algopy import ARC4Contract, arc4

class HelloWorld(ARC4Contract):
    @arc4.abimethod
    def hello(self, name: arc4.String) -> arc4.String:
        return "Hello, " + name
`;

function App() {
  const [code, setCode] = createSignal(DEFAULT_CODE);
  const { isCompiling, result, error, compile } = useCompiler();

  const handleCompile = () => {
    compile(code());
  };

  return (
    <div class="flex flex-col h-full bg-base-300" data-theme="dark">
      <Header onCompile={handleCompile} isCompiling={isCompiling()} />
      <div class="flex-1 overflow-hidden">
        <SplitPane
          left={<CodeEditor value={code()} onChange={setCode} />}
          right={<OutputPanel result={result()} error={error()} />}
        />
      </div>
    </div>
  );
}

export default App;