/**
 * TanStack AI + TanStack DB + TanStack Form + TanStack Query + TanStack Table —
 * the canonical 2026 reactive client stack.
 */

import { fetchServerSentEvents, useChat, type UseChatOptions } from "@tanstack/ai-react";
import { DbProvider, useLiveQuery, type UseLiveQueryConfig } from "@tanstack/react-db";
import type { Context } from "@tanstack/db";
import { useForm } from "@tanstack/react-form";
import {
  QueryClient,
  QueryClientProvider,
  useMutation,
  useQuery,
} from "@tanstack/react-query";
import { FlexRender, useTable } from "@tanstack/react-table";

/**
 * Shared singleton QueryClient factory for TanStack Query consumers.
 */
export function createCianfhoghlaimQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        refetchOnWindowFocus: false,
      },
    },
  });
}

/**
 * The canonical Cianfhoghlaim AI chat client backed by the Hono AG-UI SSE bridge.
 */
export function useCianfhoghlaimChat(apiUrl = "/api/agui/sse") {
  return useChat({
    connection: fetchServerSentEvents(apiUrl, {
      credentials: "include",
    }),
  } as UseChatOptions);
}

/**
 * Reactive DB query (TanStack DB) — live-data collection subscription.
 */
export function useCianfhoghlaimLiveQuery<TContext extends Context>(
  config: UseLiveQueryConfig<TContext>,
) {
  return useLiveQuery(config);
}

/**
 * Canonical form state for Cianfhoghlaim form submissions.
 */
export const useCianfhoghlaimForm = useForm;

export {
  DbProvider,
  FlexRender,
  QueryClient,
  QueryClientProvider,
  fetchServerSentEvents,
  useChat,
  useForm,
  useLiveQuery,
  useMutation,
  useQuery,
  useTable,
};
