/**
 * Shared className join helper for @cianfhoghlaim/a2ui components.
 */
export function cn(
  ...inputs: Array<string | number | boolean | null | undefined>
): string {
  return inputs
    .filter((v): v is string | number => typeof v === "string" || typeof v === "number")
    .join(" ")
    .trim();
}
