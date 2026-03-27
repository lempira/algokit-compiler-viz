import { type JSX, type Component, createSignal, onCleanup } from "solid-js";

interface SplitPaneProps {
  left: JSX.Element;
  right: JSX.Element;
  initialLeftWidth?: number;
}

export const SplitPane: Component<SplitPaneProps> = (props) => {
  const [leftWidth, setLeftWidth] = createSignal(props.initialLeftWidth ?? 50);
  let containerRef: HTMLDivElement | undefined;
  let cleanupDrag: (() => void) | undefined;

  const handleMouseDown = (e: MouseEvent) => {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = leftWidth();

    const handleMouseMove = (e: MouseEvent) => {
      if (!containerRef) return;
      const containerWidth = containerRef.offsetWidth;
      const delta = e.clientX - startX;
      const newWidth = startWidth + (delta / containerWidth) * 100;
      setLeftWidth(Math.min(Math.max(newWidth, 20), 80));
    };

    const handleMouseUp = () => {
      document.removeEventListener("mousemove", handleMouseMove);
      document.removeEventListener("mouseup", handleMouseUp);
      cleanupDrag = undefined;
    };

    document.addEventListener("mousemove", handleMouseMove);
    document.addEventListener("mouseup", handleMouseUp);

    cleanupDrag = () => {
      document.removeEventListener("mousemove", handleMouseMove);
      document.removeEventListener("mouseup", handleMouseUp);
    };
  };

  onCleanup(() => cleanupDrag?.());

  return (
    <div ref={containerRef} class="flex h-full w-full overflow-hidden">
      <div class="overflow-hidden" style={{ width: `${leftWidth()}%` }}>
        {props.left}
      </div>
      <div
        role="separator"
        aria-label="Resize panels"
        class="w-1 cursor-col-resize bg-base-300 hover:bg-primary transition-colors flex-shrink-0"
        onMouseDown={handleMouseDown}
      />
      <div class="flex-1 overflow-hidden">{props.right}</div>
    </div>
  );
};