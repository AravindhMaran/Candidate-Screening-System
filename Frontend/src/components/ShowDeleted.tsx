import { Checkbox } from "@/components/Checkbox";

interface ShowDeletedProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function ShowDeleted({ checked, onChange }: ShowDeletedProps) {
  return (
    <Checkbox checked={checked} onChange={(event) => onChange(event.target.checked)}>
      Show deleted
    </Checkbox>
  );
}
