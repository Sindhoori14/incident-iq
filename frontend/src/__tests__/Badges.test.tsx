import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { HealthBadge, SeverityBadge, StatusPill } from "../components/ui/Badges";
import { Button } from "../components/ui/Primitives";

describe("UI Badges & Primitives", () => {
  it("renders SeverityBadge text", () => {
    render(<SeverityBadge severity="SEV-1" />);
    expect(screen.getByText("SEV-1")).toBeInTheDocument();
  });

  it("renders StatusPill label", () => {
    render(<StatusPill status="investigating" />);
    expect(screen.getByText("investigating")).toBeInTheDocument();
  });

  it("renders HealthBadge readable label", () => {
    render(<HealthBadge status="operational" />);
    expect(screen.getByText("Operational")).toBeInTheDocument();
  });

  it("disables Button when disabled prop is set", () => {
    render(<Button disabled>Save</Button>);
    expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  });
});
