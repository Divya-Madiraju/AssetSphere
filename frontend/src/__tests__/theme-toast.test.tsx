import { fireEvent, render, screen } from "@testing-library/react";
import { ThemeProvider, useTheme } from "../context/ThemeContext";
import { ToastProvider, useToast } from "../context/ToastContext";

function Harness() {
  const { theme, toggleTheme } = useTheme();
  const toast = useToast();
  return (
    <div>
      <span data-testid="theme-val">{theme}</span>
      <button type="button" onClick={toggleTheme}>
        Toggle Theme
      </button>
      <button type="button" onClick={() => toast.success("Asset saved!")}>
        Notify
      </button>
    </div>
  );
}

describe("ThemeContext and ToastContext", () => {
  it("toggles dark mode class and renders toast notifications", () => {
    render(
      <ThemeProvider>
        <ToastProvider>
          <Harness />
        </ToastProvider>
      </ThemeProvider>
    );

    expect(screen.getByTestId("theme-val")).toHaveTextContent("light");
    fireEvent.click(screen.getByRole("button", { name: "Toggle Theme" }));
    expect(screen.getByTestId("theme-val")).toHaveTextContent("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);

    fireEvent.click(screen.getByRole("button", { name: "Notify" }));
    expect(screen.getByText("Asset saved!")).toBeInTheDocument();
  });
});
