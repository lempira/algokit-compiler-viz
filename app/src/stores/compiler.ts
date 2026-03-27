import { createSignal, onMount } from "solid-js";
import { compileCode, getVersions } from "../api/client";
import type { CompileResponse, PipelineStage } from "../api/types";

const [isCompiling, setIsCompiling] = createSignal(false);
const [result, setResult] = createSignal<CompileResponse | null>(null);
const [error, setError] = createSignal<string | null>(null);
const [availableVersions, setAvailableVersions] = createSignal<string[]>([]);
const [selectedVersion, setSelectedVersion] = createSignal<string>("latest");
const [latestVersion, setLatestVersion] = createSignal<string>("");

// Version loading state
const [versionsLoading, setVersionsLoading] = createSignal(false);

// Pipeline-related state
const [pipelineEnabled, setPipelineEnabled] = createSignal(false);
const [selectedStages, setSelectedStages] = createSignal<
  [PipelineStage, PipelineStage] | null
>(null);

/** Get display label for a version (e.g., "latest" -> "latest (v5.6.0)") */
const getVersionLabel = (version: string): string => {
  if (version === "latest" && latestVersion()) {
    return `latest (${latestVersion()})`;
  }
  return version;
};

// Fetch versions once at module level
let versionsInitialized = false;
function initVersions() {
  if (versionsInitialized) return;
  versionsInitialized = true;
  setVersionsLoading(true);
  getVersions()
    .then((versions) => {
      setAvailableVersions(versions.versions);
      setSelectedVersion(versions.default);
      setLatestVersion(versions.latest_version);
    })
    .catch(() => {
      setAvailableVersions(["latest"]);
    })
    .finally(() => {
      setVersionsLoading(false);
    });
}

export function useCompiler() {
  onMount(initVersions);

  const compile = async (code: string, filename = "contract.py") => {
    setIsCompiling(true);
    setError(null);
    setSelectedStages(null); // Reset selected stages on new compile

    try {
      const response = await compileCode({
        files: [{ path: filename, content: code }],
        options: {
          output_arc56: true,
          capture_pipeline: pipelineEnabled(),
        },
        puya_version: selectedVersion(),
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
    availableVersions,
    selectedVersion,
    setSelectedVersion,
    getVersionLabel,
    versionsLoading,
    // Pipeline
    pipelineEnabled,
    setPipelineEnabled,
    selectedStages,
    setSelectedStages,
  };
}