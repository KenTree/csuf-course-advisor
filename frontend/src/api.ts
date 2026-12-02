export type Course = { id: string; name: string; units: number; description?: string };
export type Option = {
  courses: (Course & {
    lower_division_elective: boolean;
    language_choice: boolean;
    satisfies_lab: boolean;
  })[];
  category: string;
  requirement_id: string;
  priority: string;
  conditional: boolean;
};
export type Plan = {
  term: string;
  recommendations: Option[];
  enrolled: Course[];
  ge: boolean;
  ge_units?: { required: number; earned: number; remaining: number } | null;
  requirements_covered: boolean;
  requirements: {
    id: string;
    label: string;
    required: number;
    completed: number;
    in_progress: number;
    remaining: number;
    lower_division_allowance: number;
    lab_due: boolean;
    lab_in_progress: boolean;
  }[];
  warnings: string[];
};
export async function getPlan(file?: File): Promise<Plan> {
  const res = await fetch(
    "/api/" + (file ? "audit" : "sample"),
    file
      ? {
          method: "POST",
          headers: { "Content-Type": "application/pdf" },
          body: file,
        }
      : {},
  );
  const data = await res.json().catch(() => null);
  if (!res.ok || !data)
    throw Error(data?.error || "The local advisor server is unavailable.");
  return data;
}
