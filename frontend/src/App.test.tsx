import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { cleanup } from "@testing-library/react";
import App from "./App";
import { api } from "./api/client";
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});
it("reviews a typed sample, requires confirmation and refreshes inventory", async () => {
  vi.spyOn(api, "health").mockResolvedValue({
    status: "ready",
    speech: "unavailable",
    examples: [],
  });
  const stock = vi
    .spyOn(api, "stock")
    .mockResolvedValue({
      customers: [{ name: "Kumar Builders", id: 1, available: 5000000 }],
      products: [],
    });
  const preview = vi
    .spyOn(api, "preview")
    .mockResolvedValue({
      transcript: "3 bags PPC cement",
      token: "test",
      lines: [],
      total: 114000,
      reply: "உறுதிப்படுத்தவும்",
      confirmable: true,
    });
  const confirm = vi
    .spyOn(api, "confirm")
    .mockResolvedValue({ id: "abc12345", total: 114000 });
  render(<App />);
  await screen.findByText("Kumar Builders");
  fireEvent.click(screen.getByRole("button", { name: /^Cement$/ }));
  fireEvent.click(screen.getByRole("button", { name: "Review order" }));
  await screen.findByRole("button", { name: "Confirm order" });
  expect(confirm).not.toHaveBeenCalled();
  expect(preview).toHaveBeenCalledWith(1, "3 bags PPC cement");
  fireEvent.click(screen.getByRole("button", { name: "Confirm order" }));
  await screen.findByText("Order confirmed");
  await waitFor(() => expect(stock).toHaveBeenCalledTimes(2));
});
