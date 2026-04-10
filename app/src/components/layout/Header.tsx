import { For, Show, type Component, type Accessor, type Setter } from "solid-js";
import type { Language, VersionMetadata } from "../../api/types";

function buildTooltip(meta: VersionMetadata): string {
  const lines: string[] = [];
  if (meta.targeted_puya_version)
    lines.push(`Targets Puya: v${meta.targeted_puya_version}`);
  if (meta.supported_avm_versions?.length)
    lines.push(`AVM: ${meta.supported_avm_versions.join(", ")}`);
  if (meta.min_node_version)
    lines.push(`Node.js: >= v${meta.min_node_version}`);
  return lines.join("\n");
}

interface HeaderProps {
  onCompile: () => void;
  isCompiling: boolean;
  availableVersions: () => string[];
  selectedVersion: () => string;
  setSelectedVersion: (version: string) => void;
  getVersionLabel: (version: string) => string;
  versionsLoading: Accessor<boolean>;
  pipelineEnabled: Accessor<boolean>;
  setPipelineEnabled: Setter<boolean>;
  language: Accessor<Language>;
  setLanguage: (lang: Language) => void;
  tsMetadata: Accessor<VersionMetadata | null>;
}

export const Header: Component<HeaderProps> = (props) => {
  return (
    <header class="navbar bg-base-200 px-4">
      <div class="flex-1 flex items-center gap-3">
        <span class="text-xl font-bold">AlgoKit Compiler Viz</span>
        <div class="join">
          <button
            class={`join-item btn ${props.language() === "python" ? "btn-active" : ""}`}
            onClick={() => props.setLanguage("python")}
          >
            Python
          </button>
          <button
            class={`join-item btn ${props.language() === "typescript" ? "btn-active" : ""}`}
            onClick={() => props.setLanguage("typescript")}
          >
            TypeScript
          </button>
        </div>
      </div>
      <div class="flex gap-3 items-center">
        <label class="label cursor-pointer gap-2">
          <span class="label-text text-sm">Pipeline</span>
          <input
            type="checkbox"
            class="toggle toggle-sm toggle-primary"
            checked={props.pipelineEnabled()}
            onChange={(e) => props.setPipelineEnabled(e.currentTarget.checked)}
          />
        </label>
        <div class="dropdown dropdown-end">
          <div tabIndex={0} role="button" class="btn gap-1">
            {props.getVersionLabel(props.selectedVersion())}
            <svg
              xmlns="http://www.w3.org/2000/svg"
              fill="none"
              viewBox="0 0 24 24"
              stroke-width="2"
              stroke="currentColor"
              class="w-3 h-3"
            >
              <path stroke-linecap="round" stroke-linejoin="round" d="M19.5 8.25l-7.5 7.5-7.5-7.5" />
            </svg>
          </div>
          <ul
            tabIndex={0}
            class="dropdown-content z-10 menu bg-base-200 rounded-box shadow-lg p-2 mt-1 w-max"
          >
            <For each={props.availableVersions()}>
              {(version) => (
                <li>
                  <button
                    class={`text-sm flex items-center gap-2 whitespace-nowrap ${version === props.selectedVersion() ? "active" : ""}`}
                    onClick={() => {
                      props.setSelectedVersion(version);
                      (document.activeElement as HTMLElement)?.blur();
                    }}
                  >
                    <span>{props.getVersionLabel(version)}</span>
                    <Show when={props.language() === "typescript" && props.tsMetadata()}>
                      <div
                        class="tooltip tooltip-left"
                        data-tip={buildTooltip(props.tsMetadata()!)}
                      >
                        <svg
                          xmlns="http://www.w3.org/2000/svg"
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke-width="1.5"
                          stroke="currentColor"
                          class="w-4 h-4 opacity-50 hover:opacity-100"
                        >
                          <path
                            stroke-linecap="round"
                            stroke-linejoin="round"
                            d="M11.25 11.25l.041-.02a.75.75 0 011.063.852l-.708 2.836a.75.75 0 001.063.853l.041-.021M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-9-3.75h.008v.008H12V8.25z"
                          />
                        </svg>
                      </div>
                    </Show>
                  </button>
                </li>
              )}
            </For>
          </ul>
        </div>
        <button
          class="btn btn-primary"
          onClick={props.onCompile}
          disabled={props.isCompiling}
        >
          {props.isCompiling ? (
            <span class="loading loading-spinner loading-sm" />
          ) : null}
          Compile
        </button>
      </div>
    </header>
  );
};
