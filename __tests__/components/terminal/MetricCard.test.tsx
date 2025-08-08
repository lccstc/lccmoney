import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { MetricCard } from "@/components/terminal/MetricCard";

describe("MetricCard", () => {
  it("renders basic metric card", () => {
    render(
      <MetricCard
        title="Test Metric"
        value="1,234"
      />
    );

    expect(screen.getByText("Test Metric")).toBeInTheDocument();
    expect(screen.getByText("1,234")).toBeInTheDocument();
  });

  it("displays change percentage when provided", () => {
    render(
      <MetricCard
        title="Test Metric"
        value={1000}
        change={5.67}
        changeLabel="24h"
      />
    );

    expect(screen.getByText("+5.67%")).toBeInTheDocument();
    expect(screen.getByText("24h")).toBeInTheDocument();
  });

  it("shows negative change with proper styling", () => {
    render(
      <MetricCard
        title="Test Metric"
        value={1000}
        change={-3.45}
      />
    );

    const changeElement = screen.getByText("-3.45%");
    expect(changeElement).toBeInTheDocument();
    expect(changeElement).toHaveClass("text-danger");
  });

  it("shows positive change with proper styling", () => {
    render(
      <MetricCard
        title="Test Metric"
        value={1000}
        change={2.34}
      />
    );

    const changeElement = screen.getByText("+2.34%");
    expect(changeElement).toHaveClass("text-success");
  });

  it("renders loading state", () => {
    render(
      <MetricCard
        title="Test Metric"
        value="Loading..."
        loading={true}
      />
    );

    const loadingElement = screen.getByTestId("loading-skeleton");
    expect(loadingElement).toHaveClass("animate-pulse");
  });

  it("applies status color classes", () => {
    const { rerender } = render(
      <MetricCard
        title="Test Metric"
        value="1,234"
        status="positive"
      />
    );

    expect(screen.getByText("1,234")).toHaveClass("text-success");

    rerender(
      <MetricCard
        title="Test Metric"
        value="1,234"
        status="negative"
      />
    );

    expect(screen.getByText("1,234")).toHaveClass("text-danger");
  });

  it("renders description when provided", () => {
    render(
      <MetricCard
        title="Test Metric"
        value="1,234"
        description="This is a test description"
      />
    );

    expect(screen.getByText("This is a test description")).toBeInTheDocument();
  });

  it("formats numeric values correctly", () => {
    render(
      <MetricCard
        title="Test Metric"
        value={1234567}
      />
    );

    expect(screen.getByText("1,234,567")).toBeInTheDocument();
  });

  it("applies size classes correctly", () => {
    const { rerender } = render(
      <MetricCard
        title="Test Metric"
        value="1,234"
        size="sm"
      />
    );

    expect(screen.getByText("1,234")).toHaveClass("text-lg");

    rerender(
      <MetricCard
        title="Test Metric"
        value="1,234"
        size="lg"
      />
    );

    expect(screen.getByText("1,234")).toHaveClass("text-3xl");
  });
});