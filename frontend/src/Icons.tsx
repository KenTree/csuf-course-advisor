const paths: Record<string, string> = {
  book: "M3 5q5-2 9 1 4-3 9-1v14q-5-2-9 1-4-3-9-1z M12 6v14",
  upload: "M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5",
  file: "M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h5",
  sliders: "M3 7h8m4 0h6M3 17h3m4 0h11 M11 4v6 M7 14v6",
  list: "M9 6h12M9 12h12M9 18h12M3 6h1M3 12h1M3 18h1",
  arrow: "M4 12h15m-6-6 6 6-6 6",
  lock: "M6 10h12v11H6z M9 10V7a3 3 0 0 1 6 0v3",
  plus: "M12 5v14M5 12h14",
  check: "m4 12 5 5L20 6",
};
export function Icon({ name, size = 20 }: { name: string; size?: number }) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={paths[name]} />
    </svg>
  );
}
