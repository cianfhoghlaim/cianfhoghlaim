import { createFileRoute } from "@tanstack/react-router";
import { DevWorkbenchPage } from "../../components/DevWorkbenchPage";

export const Route = createFileRoute("/dev/workbench" as never)({
  component: DevWorkbenchPage,
});
