import type { Component } from "solid-js";

interface HeaderProps {
  onCompile: () => void;
  isCompiling: boolean;
}

export const Header: Component<HeaderProps> = (props) => {
  return (
    <header class="navbar bg-base-200 px-4">
      <div class="flex-1">
        <span class="text-xl font-bold">AlgoKit Compiler Viz</span>
      </div>
      <div class="flex-none">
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