import { type JSX, type Component, createSignal, For, createEffect } from "solid-js";

interface Tab {
  id: string;
  label: string;
  badge?: string | number;
  content: JSX.Element;
}

interface TabPanelProps {
  tabs: Tab[];
  defaultTab?: string;
  activeTab?: string;
  onTabChange?: (id: string) => void;
  headerRight?: JSX.Element;
}

export const TabPanel: Component<TabPanelProps> = (props) => {
  const [internalTab, setInternalTab] = createSignal(
    props.activeTab || props.defaultTab || props.tabs[0]?.id
  );

  // Sync internal state when controlled activeTab changes
  createEffect(() => {
    if (props.activeTab !== undefined) {
      setInternalTab(props.activeTab);
    }
  });

  const activeTab = () => props.activeTab ?? internalTab();

  const handleTabChange = (id: string) => {
    setInternalTab(id);
    props.onTabChange?.(id);
  };

  return (
    <div class="h-full flex flex-col">
      <div class="flex items-center bg-base-200 px-2">
        <div role="tablist" class="tabs tabs-bordered flex-1">
          <For each={props.tabs}>
            {(tab) => (
              <button
                role="tab"
                aria-selected={activeTab() === tab.id}
                aria-controls={`tabpanel-${tab.id}`}
                class={`tab ${activeTab() === tab.id ? "tab-active" : ""}`}
                onClick={() => handleTabChange(tab.id)}
              >
                {tab.label}
                {tab.badge !== undefined && (
                  <span class="badge badge-sm ml-2">{tab.badge}</span>
                )}
              </button>
            )}
          </For>
        </div>
        {props.headerRight}
      </div>
      <div class="flex-1 overflow-auto">
        <For each={props.tabs}>
          {(tab) => (
            <div
              id={`tabpanel-${tab.id}`}
              role="tabpanel"
              class={activeTab() === tab.id ? "block h-full" : "hidden"}
            >
              {tab.content}
            </div>
          )}
        </For>
      </div>
    </div>
  );
};