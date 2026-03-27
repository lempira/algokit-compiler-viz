import { type Component, createSignal, For } from "solid-js";
import { TealViewer } from "./TealViewer";
import type { CompiledContract } from "../../api/types";

interface ProgramsPanelProps {
  contract?: CompiledContract;
}

export const ProgramsPanel: Component<ProgramsPanelProps> = (props) => {
  const [activeSubTab, setActiveSubTab] = createSignal<"approval" | "clear">("approval");

  const subTabs = [
    { id: "approval" as const, label: "Approval" },
    { id: "clear" as const, label: "Clear" },
  ];

  return (
    <div class="h-full flex flex-col">
      <div role="tablist" class="tabs tabs-bordered tabs-sm bg-base-300/50 px-2">
        <For each={subTabs}>
          {(tab) => (
            <button
              role="tab"
              aria-selected={activeSubTab() === tab.id}
              aria-controls={`tabpanel-${tab.id}`}
              class={`tab ${activeSubTab() === tab.id ? "tab-active" : ""}`}
              onClick={() => setActiveSubTab(tab.id)}
            >
              {tab.label}
            </button>
          )}
        </For>
      </div>
      <div class="flex-1 overflow-hidden">
        <div id="tabpanel-approval" role="tabpanel" class={activeSubTab() === "approval" ? "block h-full" : "hidden"}>
          <TealViewer
            teal={props.contract?.approval_program.teal}
            label="approval"
          />
        </div>
        <div id="tabpanel-clear" role="tabpanel" class={activeSubTab() === "clear" ? "block h-full" : "hidden"}>
          <TealViewer
            teal={props.contract?.clear_program.teal}
            label="clear"
          />
        </div>
      </div>
    </div>
  );
};