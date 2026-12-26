/**
 * Take the chosen file out of a file input.
 *
 * It is copied, so what is sent is what was chosen even if the file changes on disk. The input
 * is cleared, so the same file can be chosen again after it has been fixed.
 */
export async function takeFile(input: HTMLInputElement): Promise<File | null> {
  const chosen = input.files?.[0];
  if (!chosen) return null;
  const copy = new File([await chosen.arrayBuffer()], chosen.name, { type: chosen.type });
  input.value = "";
  return copy;
}
