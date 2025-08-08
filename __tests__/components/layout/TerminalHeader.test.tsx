import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { TerminalHeader } from "@/components/layout/TerminalHeader";

describe("TerminalHeader", () => {
  it("renders terminal title", () => {
    render(<TerminalHeader />);
    
    expect(screen.getByText("SORARE ANALYTICS TERMINAL v2.1.0")).toBeInTheDocument();
  });

  it("shows financial metrics on desktop mode", () => {
    render(<TerminalHeader testMode="desktop" />);
    
    expect(screen.getByText(/PORTFOLIO:/)).toBeInTheDocument();
    expect(screen.getByText(/P&L:/)).toBeInTheDocument();
    expect(screen.getByText(/ROI:/)).toBeInTheDocument();
    expect(screen.getByText(/ALERTS:/)).toBeInTheDocument();
  });

  it("hides financial metrics on mobile mode", () => {
    render(<TerminalHeader testMode="mobile" />);
    
    expect(screen.queryByText(/PORTFOLIO:/)).not.toBeInTheDocument();
    expect(screen.queryByText(/P&L:/)).not.toBeInTheDocument();
  });

  it("shows financial metrics on tablet mode", () => {
    render(<TerminalHeader testMode="tablet" />);
    
    expect(screen.getByText(/PORTFOLIO:/)).toBeInTheDocument();
    expect(screen.getByText(/P&L:/)).toBeInTheDocument();
  });

  it("applies custom className", () => {
    const { container } = render(<TerminalHeader className="custom-class" />);
    
    expect(container.firstChild).toHaveClass("custom-class");
  });

  it("has proper styling classes", () => {
    const { container } = render(<TerminalHeader />);
    const headerElement = container.firstChild as HTMLElement;
    
    expect(headerElement).toHaveClass("bg-gradient-to-b");
    expect(headerElement).toHaveClass("from-terminal-elevated");
    expect(headerElement).toHaveClass("to-terminal-dark");
    expect(headerElement).toHaveClass("border-b");
    expect(headerElement).toHaveClass("font-mono");
  });
});