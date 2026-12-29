import { render, screen } from "@testing-library/react";
import { Badge, Button, Card, CardHeader, Input, StatCard } from "../components/ui/primitives";

describe("UI primitives", () => {
  it("renders Button loading state, Badge, Input error, and StatCard", () => {
    render(
      <Card>
        <CardHeader title="Portfolio" subtitle="Overview" />
        <Button loading>Saving</Button>
        <Badge variant="success">Active</Badge>
        <Input label="Asset Name" error="Required" />
        <StatCard label="Total Value" value="$250,000" hint="12 assets" />
      </Card>
    );

    expect(screen.getByText("Portfolio")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Saving" })).toBeDisabled();
    expect(screen.getByLabelText("Asset Name")).toBeInTheDocument();
    expect(screen.getByText("Active")).toBeInTheDocument();
    expect(screen.getByText("Required")).toBeInTheDocument();
    expect(screen.getByText("$250,000")).toBeInTheDocument();
  });
});
