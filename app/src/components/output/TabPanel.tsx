import { type JSX, type Component, createSignal, For } from "solid-js";

interface Tab {
  id: string;
  label: string;
  badge?: string | number;
  content: JSX.Element;
}

interface TabPanelProps {
  tabs: Tab[];
  defaultTab?: string;
}

export const TabPanel: Component<TabPanelProps> = (props) => {
  const [activeTab, setActiveTab] = createSignal(
    props.defaultTab || props.tabs[0]?.id
  );

  return (
    <div class="h-full flex flex-col">
      <div role="tablist" class="tabs tabs-bordered bg-base-200 px-2">
        <For each={props.tabs}>
          {(tab) => (
            <button
              role="tab"
              class={`tab ${activeTab() === tab.id ? "tab-active" : ""}`}
              onClick={() => setActiveTab(tab.id)}
            >
              {tab.label}
              {tab.badge !== undefined && (
                <span class="badge badge-sm ml-2">{tab.badge}</span>
              )}
            </button>
          )}
        </For>
      </div>
      <div class="flex-1 overflow-auto">
        <For each={props.tabs}>
          {(tab) => (
            <div class={activeTab() === tab.id ? "block h-full" : "hidden"}>
              {tab.content}
            </div>
          )}
        </For>
      </div>
    </div>
  );
};