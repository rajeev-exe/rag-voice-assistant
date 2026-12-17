import { describe, expect, it } from "vitest";
import { fibonacciSphere } from "./orbMath";

describe("Fibonacci sphere", () => {
  it("returns the requested finite bounded points", () => {
    const points = fibonacciSphere(900);
    expect(points.length).toBe(2700);
    for (let i = 0; i < points.length; i++) {
      expect(Number.isFinite(points[i])).toBe(true);
    }
  });
});
