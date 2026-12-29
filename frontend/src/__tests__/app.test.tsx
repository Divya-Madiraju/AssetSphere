import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import App from "../App";

describe("App bootstrap and route protection", () => {
  it("redirects unauthenticated users cleanly to the Sign In workspace", async () => {
    window.history.pushState({}, "", "/dashboard");
    render(<App />);
    expect(await screen.findByText("Sign in to AssetSphere")).toBeInTheDocument();
  });
});
