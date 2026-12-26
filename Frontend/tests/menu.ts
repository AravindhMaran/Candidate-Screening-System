import { fireEvent, screen } from "@testing-library/react";

/** Opens the menu of less-used actions for this person or thing, and chooses one. */
export function chooseInMenu(of: string, action: string) {
  fireEvent.click(screen.getByRole("button", { name: `More actions for ${of}` }));
  fireEvent.click(screen.getByRole("menuitem", { name: action }));
}
