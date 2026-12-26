import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// The test browser may not support opening dialogs.
HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) {
  this.open = true;
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
