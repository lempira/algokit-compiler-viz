import { For, type Component, type Accessor, type Setter } from "solid-js";

interface HeaderProps {
  onCompile: () => void;
  isCompiling: boolean;
  availableVersions: Accessor<string[]>;
  selectedVersion: Accessor<string>;
  setSelectedVersion: Setter<string>;
  getVersionLabel: (version: string) => string;
}

export const Header: Component<HeaderProps> = (props) => {
  return (
    <header class="navbar bg-base-200 px-4">
      <div class="flex-1">
        <span class="text-xl font-bold">AlgoKit Compiler Viz</span>
      </div>
      <div class="flex-none gap-2">
        <select
          class="select select-bordered select-sm"
          value={props.selectedVersion()}
          onChange={(e) => props.setSelectedVersion(e.currentTarget.value)}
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