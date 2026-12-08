import { RouterProvider } from "@tanstack/react-router";
import * as React from "react";
import { createRoot } from "react-dom/client";

import { createAppRouter } from "./router";
import "./styles.css";

const router = createAppRouter();
const container = document.getElementById("root");
if (container) {
  createRoot(container).render(
    <React.StrictMode>
      <RouterProvider router={router} />
    </React.StrictMode>,
  );
}
