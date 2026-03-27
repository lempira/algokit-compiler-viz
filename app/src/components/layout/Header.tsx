import { For, type Component, type Accessor, type Setter } from "solid-js";

interface HeaderProps {
  onCompile: () => void;
  isCompiling: boolean;
  availableVersions: Accessor<string[]>;
  selectedVersion: Accessor<string>;
  setSelectedVersion: Setter<string>;
  getVersionLabel: (version: string) => string;
  versionsLoading: Accessor<boolean>;
  pipelineEnabled: Accessor<boolean>;
  setPipelineEnabled: Setter<boolean>;
}

export const Header: Component<HeaderProps> = (props) => {
  return (
    <header class="navbar bg-base-200 px-4">
      <div class="flex-1">
        <span class="text-xl font-bold">AlgoKit Compiler Viz</span>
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
        <select
          class="select select-bordered"
          value={props.selectedVersion()}
          onChange={(e) => props.setSelectedVersion(e.currentTarget.value)}
          disabled={props.versionsLoading()}
        >
          <For each={props.availableVersions()}>
            {(version) => (
              <option value={version}>{props.getVersionLabel(version)}</option>
            )}
          </For>
        </select>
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
