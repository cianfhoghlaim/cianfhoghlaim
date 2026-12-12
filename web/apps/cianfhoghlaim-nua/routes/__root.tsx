/**
 * Root layout for the consolidated cianfhoghlaim-nua TanStack Start 1.0 app.
 */

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  HeadContent,
  Outlet,
  Scripts,
  createRootRouteWithContext,
} from "@tanstack/react-router";
import { TanStackRouterDevtools } from "@tanstack/react-router-devtools";
import * as React from "react";

import { CianfhoghlaimOS } from "../src/components/CianfhoghlaimOS";
import { CopilotKitProvider } from "../src/copilot/CopilotKitProvider";

export type RouterAppContext = Record<string, never>;

export const Route = createRootRouteWithContext<RouterAppContext>()({
  head: () => ({
    meta: [
      { charSet: "utf-8" },
      { name: "viewport", content: "width=device-width, initial-scale=1" },
      { title: "cianfhoghlaim-nua · British Isles AI Education Platform" },
      {
        name: "description",
        content:
          "The British Isles education platform — chat with your syllabus, generate study plans, author BAML quest packs, and explore all 8 jurisdictions.",
      },
    ],
  }),
  component: RootComponent,
});

function RootComponent(): React.ReactElement {
  const [queryClient] = React.useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 30_000,
            refetchOnWindowFocus: false,
          },
        },
      }),
  );

  return (
    <RootDocument>
      <QueryClientProvider client={queryClient}>
        <CopilotKitProvider>
          <CianfhoghlaimOS>
            <Outlet />
          </CianfhoghlaimOS>
        </CopilotKitProvider>
      </QueryClientProvider>
    </RootDocument>
  );
}

function RootDocument({
  children,
}: {
  children: React.ReactNode;
}): React.ReactElement {
  return (
    <html lang="en">
      <head>
        <HeadContent />
      </head>
      <body className="bg-slate-50 text-slate-900 antialiased">
        {children}
        <Scripts />
        {import.meta.env.DEV ? <TanStackRouterDevtools /> : null}
      </body>
    </html>
  );
}
