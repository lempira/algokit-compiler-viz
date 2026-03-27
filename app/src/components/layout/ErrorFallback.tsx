import { type Component } from "solid-js";

interface ErrorFallbackProps {
  error: Error;
  reset: () => void;
}

export const ErrorFallback: Component<ErrorFallbackProps> = (props) => {
  return (
    <div
      class="flex flex-col items-center justify-center h-full bg-base-300 text-base-content"
      data-theme="dark"
    >
      <div class="alert alert-error max-w-lg">
        <svg
          xmlns="http://www.w3.org/2000/svg"
          class="stroke-current shrink-0 h-6 w-6"
          fill="none"
          viewBox="0 0 24 24"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
        <div>
          <h3 class="font-bold">Something went wrong</h3>
          <p class="text-sm">{props.error.message}</p>
        </div>
      </div>
      <button class="btn btn-primary mt-4" onClick={props.reset}>
        Try Again
      </button>
    </div>
  );
};