import { Ellipsis, type LucideIcon } from "lucide-react";
import { type CSSProperties, type KeyboardEvent, useEffect, useRef, useState } from "react";
import { Link } from "react-router";

export interface MenuItem {
  label: string;
  icon: LucideIcon;
  /** Opens a page. Use this or onSelect. */
  to?: string;
  onSelect?: () => void;
  /** For deleting. Shown in red, below a line. */
  danger?: boolean;
}

interface MenuProps {
  /** What the button is called, such as "More actions for React Developer". */
  label: string;
  items: MenuItem[];
  disabled?: boolean;
}

const WIDTH = 216;
const ROOM_NEEDED = 260;

/** The less-used actions, behind a button with three dots. */
export function Menu({ label, items, disabled }: MenuProps) {
  // It is placed on the window, so a table that scrolls cannot cut it off.
  const [place, setPlace] = useState<CSSProperties | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const isOpen = place !== null;

  function open() {
    if (!button.current) return;
    const edge = button.current.getBoundingClientRect();
    const windowWidth = document.documentElement.clientWidth;
    const right = Math.max(8, Math.min(windowWidth - edge.right, windowWidth - WIDTH - 8));
    const opensUp = window.innerHeight - edge.bottom < ROOM_NEEDED && edge.top > ROOM_NEEDED;
    setPlace({
      width: WIDTH,
      right,
      ...(opensUp ? { bottom: window.innerHeight - edge.top + 4 } : { top: edge.bottom + 4 }),
    });
  }

  function close() {
    button.current?.focus();
    setPlace(null);
  }

  useEffect(() => {
    if (!isOpen) return;
    list.current?.querySelector<HTMLElement>("[role=menuitem]")?.focus({ preventScroll: true });
    const leave = () => setPlace(null);
    const top = button.current?.getBoundingClientRect().top;
    // The end of an earlier scroll can arrive late, so check that the button really moved.
    const onScroll = () => {
      if (button.current?.getBoundingClientRect().top !== top) leave();
    };
    const onPointerDown = (event: PointerEvent) => {
      if (!box.current?.contains(event.target as Node)) leave();
    };
    document.addEventListener("pointerdown", onPointerDown);
    window.addEventListener("scroll", onScroll, true);
    window.addEventListener("resize", leave);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("scroll", onScroll, true);
      window.removeEventListener("resize", leave);
    };
  }, [isOpen]);

  function onKeyDown(event: KeyboardEvent) {
    const options = [...(list.current?.querySelectorAll<HTMLElement>("[role=menuitem]") ?? [])];
    const current = options.indexOf(document.activeElement as HTMLElement);
    const targets: Record<string, number> = {
      ArrowDown: (current + 1) % options.length,
      ArrowUp: (current - 1 + options.length) % options.length,
      Home: 0,
      End: options.length - 1,
    };
    const target = targets[event.key];
    if (target !== undefined) {
      event.preventDefault();
      options[target]?.focus();
    }
    if (event.key === "Escape") {
      event.preventDefault();
      close();
    }
    if (event.key === "Tab") setPlace(null);
  }

  return (
    <div ref={box} className="relative">
      <button
        ref={button}
        type="button"
        aria-label={label}
        aria-haspopup="menu"
        aria-expanded={isOpen}
        disabled={disabled}
        onClick={() => (isOpen ? close() : open())}
        className="focus-ring grid size-9 cursor-pointer place-items-center rounded-md text-muted hover:bg-hover hover:text-ink aria-expanded:bg-hover aria-expanded:text-ink disabled:cursor-not-allowed disabled:opacity-55 max-md:size-10"
      >
        <Ellipsis aria-hidden="true" className="size-4.5" />
      </button>
      {place && (
        <div
          ref={list}
          role="menu"
          aria-label={label}
          style={place}
          onKeyDown={onKeyDown}
          className="fixed z-30 rounded-lg border border-edge bg-raised p-1.5 shadow-lg shadow-black/20"
        >
          {items.map((item) => (
            <Item
              key={item.label}
              item={item}
              hasLine={Boolean(item.danger) && items.length > 1}
              onChoose={() => {
                close();
                item.onSelect?.();
              }}
            />
          ))}
        </div>
      )}
    </div>
  );
}

interface ItemProps {
  item: MenuItem;
  hasLine: boolean;
  onChoose: () => void;
}

function Item({ item, hasLine, onChoose }: ItemProps) {
  const { icon: Icon, label, to, danger } = item;
  const props = {
    role: "menuitem",
    tabIndex: -1,
    onClick: onChoose,
    className: `flex min-h-9 w-full cursor-pointer items-center gap-2.5 rounded-md px-2.5 text-left text-sm hover:bg-hover focus-visible:bg-hover focus-visible:outline-2 focus-visible:outline-link max-md:min-h-11 ${danger ? "text-bad" : ""}`,
  };
  const content = (
    <>
      <Icon aria-hidden="true" className={`size-4 shrink-0 ${danger ? "" : "text-muted"}`} />
      {label}
    </>
  );
  return (
    <>
      {hasLine && <div role="separator" className="-mx-1.5 my-1.5 border-t border-line" />}
      {to ? (
        <Link to={to} {...props}>
          {content}
        </Link>
      ) : (
        <button type="button" {...props}>
          {content}
        </button>
      )}
    </>
  );
}
