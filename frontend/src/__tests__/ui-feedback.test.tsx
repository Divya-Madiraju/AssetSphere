import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { Alert, EmptyState, Modal, Tabs } from "../components/ui/feedback";

describe("UI feedback components", () => {
  it("renders Modal, Tabs, Alert, and EmptyState cleanly", () => {
    const onClose = vi.fn();
    const onTabChange = vi.fn();

    render(
      <div>
        <Modal open title="Assign Asset" onClose={onClose}>
          <p>Modal content</p>
        </Modal>
        <Tabs
          tabs={[
            { id: "all", label: "All", badge: 4 },
            { id: "open", label: "Open" },
          ]}
          activeTab="all"
          onChange={onTabChange}
        />
        <Alert variant="error" title="Error" message="Failed to save" />
        <EmptyState title="No Records" description="Create your first item" />
      </div>
    );

    expect(screen.getByRole("dialog", { name: "Assign Asset" })).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText("Close modal"));
    expect(onClose).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(onTabChange).toHaveBeenCalledWith("open");
    expect(screen.getByText("Failed to save")).toBeInTheDocument();
    expect(screen.getByText("No Records")).toBeInTheDocument();
  });
});
