import { createSignal, onMount } from "solid-js";
import { compileCode, getVersions } from "../api/client";
import type {
  CompileResponse,
  Language,
  PipelineStage,
  VersionMetadata,
} from "../api/types";
import { detectLanguage } from "../utils/language-detect";

const [isCompiling, setIsCompiling] = createSignal(false);
const [result, setResult] = createSignal<CompileResponse | null>(null);
const [error, setError] = createSignal<string | null>(null);

// Language state
const [language, setLanguageSignal] = createSignal<Language>("python");
const [languageOverridden, setLanguageOverridden] = createSignal(false);

// Per-language version state
const [pythonVersions, setPythonVersions] = createSignal<string[]>([]);
const [tsVersions, setTsVersions] = createSignal<string[]>([]);
const [selectedPythonVersion, setSelectedPythonVersion] =
  createSignal<string>("latest");
const [selectedTsVersion, setSelectedTsVersion] =
  createSignal<string>("latest");
const [latestPythonVersion, setLatestPythonVersion] = createSignal<string>("");
const [latestTsVersion, setLatestTsVersion] = createSignal<string>("");
const [tsMetadata, setTsMetadata] = createSignal<VersionMetadata | null>(null);

// Version loading state
const [versionsLoading, setVersionsLoading] = createSignal(false);

// Pipeline-related state
const [pipelineEnabled, setPipelineEnabled] = createSignal(false);
const [selectedStages, setSelectedStages] = createSignal<
  [PipelineStage, PipelineStage] | null
>(null);

/** Get the versions list for the current language */
const availableVersions = () =>
  language() === "typescript" ? tsVersions() : pythonVersions();

/** Get the selected version for the current language */
const selectedVersion = () =>
  language() === "typescript" ? selectedTsVersion() : selectedPythonVersion();

/** Set the selected version for the current language */
const setSelectedVersion = (version: string) => {
  if (language() === "typescript") {
    setSelectedTsVersion(version);
  } else {
    setSelectedPythonVersion(version);
  }
};

/** Get display label for a version (e.g., "latest" -> "latest (v5.6.0)") */
const getVersionLabel = (version: string): string => {
  if (version === "latest") {
    const latestStr =
      language() === "typescript" ? latestTsVersion() : latestPythonVersion();
    if (latestStr) return `latest (${latestStr})`;
  }
  return version;
};

/** Manually set the language (overrides auto-detection) */
const setLanguage = (lang: Language) => {
  setLanguageSignal(lang);
  setLanguageOverridden(true);
};

/** Reset to auto-detection mode */
const resetLanguageOverride = () => {
  setLanguageOverridden(false);
};

/** Update detected language from code content (called on code changes) */
const updateDetectedLanguage = (code: string) => {
  if (languageOverridden()) return;
  const detection = detectLanguage(code);
  if (detection.confidence === "high") {
    setLanguageSignal(detection.language);
  }
};

// Fetch versions once at module level
let versionsInitialized = false;
function initVersions() {
  if (versionsInitialized) return;
  versionsInitialized = true;
  setVersionsLoading(true);
  getVersions()
    .then((versions) => {
      setPythonVersions(versions.python_versions);
      setTsVersions(versions.typescript_versions);
      setSelectedPythonVersion(versions.default);
      setSelectedTsVersion(versions.default);
      setLatestPythonVersion(versions.latest_python_version);
      setLatestTsVersion(versions.latest_typescript_version);
      setTsMetadata(versions.typescript_metadata ?? null);
    })
    .catch(() => {
      setPythonVersions(["latest"]);
      setTsVersions(["latest"]);
    })
    .finally(() => {
      setVersionsLoading(false);
    });
}

export function useCompiler() {
  onMount(initVersions);

  const compile = async (code: string) => {
    const lang = language();
    const filename =
      lang === "typescript" ? "contract.algo.ts" : "contract.py";

    setIsCompiling(true);
    setError(null);
    setSelectedStages(null);

    try {
      const response = await compileCode({
        files: [{ path: filename, content: code }],
        options: {
          output_arc56: true,
          capture_pipeline: pipelineEnabled(),
        },
        language: lang,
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
    // Language
    language,
    setLanguage,
    languageOverridden,
    resetLanguageOverride,
    updateDetectedLanguage,
    // Versions
    availableVersions,
    selectedVersion,
    setSelectedVersion,
    getVersionLabel,
    versionsLoading,
    tsMetadata,
    // Pipeline
    pipelineEnabled,
    setPipelineEnabled,
    selectedStages,
    setSelectedStages,
  };
}