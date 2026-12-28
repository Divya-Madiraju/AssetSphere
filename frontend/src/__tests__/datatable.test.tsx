import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { DataTable } from "../components/ui/DataTable";

interface Row {
  id: string;
  tag: string;
  name: string;
}

describe("DataTable", () => {
  it("renders rows, handles sorting and pagination clicks", () => {
    const onSort = vi.fn();
    const onPageChange = vi.fn();
    const onRowClick = vi.fn();

    const rows: Row[] = [
      { id: "1", tag: "AST-001", name: "CNC Lathe" },
      { id: "2", tag: "AST-002", name: "Server Rack" },
    ];

    render(
      <DataTable
        rows={rows}
        rowKey={(r) => r.id}
        columns={[
          { key: "asset_tag", header: "Asset Tag", sortable: true, render: (r) => r.tag },
          { key: "name", header: "Name", render: (r) => r.name },
        ]}
        sortBy="asset_tag"
        sortOrder="asc"
        onSort={onSort}
        page={1}
        totalPages={3}
        totalItems={6}
        onPageChange={onPageChange}
        onRowClick={onRowClick}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: "Asset Tag" }));
    expect(onSort).toHaveBeenCalledWith("asset_tag");

    fireEvent.click(screen.getByRole("button", { name: /Next/i }));
    expect(onPageChange).toHaveBeenCalledWith(2);

    fireEvent.click(screen.getByText("CNC Lathe"));
    expect(onRowClick).toHaveBeenCalledWith(rows[0]);
  });

  it("renders empty state when rows array is empty", () => {
    render(
      <DataTable
        rows={[]}
        rowKey={(r: Row) => r.id}
        columns={[{ key: "name", header: "Name", render: (r) => r.name }]}
        emptyTitle="No assets available"
      />
    );
    expect(screen.getByText("No assets available")).toBeInTheDocument();
  });
});
