import { render, screen } from "@testing-library/react";
import App from "../App";

describe("App bootstrap", () => {
  it("renders AssetSphere platform heading", () => {
    render(<App />);
    expect(screen.getByText("AssetSphere")).toBeInTheDocument();
  });
});
