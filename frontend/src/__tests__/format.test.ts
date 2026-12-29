import { describe, expect, it } from "vitest";
import { formatMinutes, SLA_WINDOWS } from "../lib/format";

describe("format helpers", () => {
  it("formats durations cleanly", () => {
    expect(formatMinutes(0)).toBe("0m");
    expect(formatMinutes(42)).toBe("42m");
    expect(formatMinutes(60)).toBe("1h");
    expect(formatMinutes(95)).toBe("1h 35m");
  });

  it("defines SLA windows for all severities", () => {
    expect(SLA_WINDOWS["SEV-1"].ack).toBe("15 min");
    expect(SLA_WINDOWS["SEV-4"].resolve).toBe("72 hours");
  });
});
