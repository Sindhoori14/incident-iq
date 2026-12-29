import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { ConfirmDialog } from "../components/ui/ConfirmDialog";

describe("ConfirmDialog", () => {
  it("invokes onConfirm and onCancel callbacks", () => {
    const onConfirm = vi.fn();
    const onCancel = vi.fn();
    render(
      <ConfirmDialog
        open
        title="Delete Webhook"
        description="Are you sure?"
        confirmLabel="Delete"
        onCancel={onCancel}
        onConfirm={onConfirm}
      />
    );
    expect(screen.getByText("Delete Webhook")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Delete" }));
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
    expect(onCancel).toHaveBeenCalledTimes(1);
  });
});
