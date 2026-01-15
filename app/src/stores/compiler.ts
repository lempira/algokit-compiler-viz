import { createSignal } from "solid-js";
import { compileCode } from "../api/client";
import type { CompileResponse } from "../api/types";

const [isCompiling, setIsCompiling] = createSignal(false);
const [result, setResult] = createSignal<CompileResponse | null>(null);
const [error, setError] = createSignal<string | null>(null);

export function useCompiler() {
  const compile = async (code: string, filename = "contract.py") => {
    setIsCompiling(true);
    setError(null);

    try {
      const response = await compileCode({
        files: [{ path: filename, content: code }],
        options: { output_arc56: true },
      });
      setResult(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Compilation failed");
    } finally {
      setIsCompiling(false);
    }
  };

  return {
    isCompiling,
    result,
    error,
    compile,
  };
}