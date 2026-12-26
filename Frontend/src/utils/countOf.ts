/** countOf(1, "question") is "1 question", and countOf(2, "question") is "2 questions". */
export function countOf(count: number, noun: string): string {
  return `${count} ${noun}${count === 1 ? "" : "s"}`;
}
