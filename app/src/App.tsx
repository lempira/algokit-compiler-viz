import { createSignal } from "solid-js";
import { Header } from "./components/layout/Header";
import { SplitPane } from "./components/layout/SplitPane";
import { CodeEditor } from "./components/editor/CodeEditor";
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
          right={
            <div class="h-full p-4 overflow-auto">
              {error() && <div class="alert alert-error mb-4">{error()}</div>}
              {result() && (
                <div class="space-y-4">
                  <div class="text-sm text-base-content/70">
                    Compiled in {result()!.metrics.compilation_time_seconds}s
                  </div>
                  {result()!.contracts.map((contract) => (
                    <div class="card bg-base-200">
                      <div class="card-body">
                        <h2 class="card-title">{contract.name}</h2>
                        <div class="text-sm">
                          <span class="badge badge-ghost">
                            {contract.approval_program.stats.op_count} ops
                          </span>
                          <span class="badge badge-ghost ml-2">
                            {contract.approval_program.stats.size_bytes} bytes
                          </span>
                        </div>
                        <pre class="bg-base-300 p-2 rounded text-xs overflow-auto max-h-64">
                          {contract.approval_program.teal}
                        </pre>
                      </div>
                    </div>
                  ))}
                </div>
              )}
              {!result() && !error() && (
                <div class="flex items-center justify-center h-full text-base-content/50">
                  Click Compile to see results
                </div>
              )}
            </div>
          }
        />
      </div>
    </div>
  );
}

export default App;