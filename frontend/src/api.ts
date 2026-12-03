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
const auditStream = "application/x-ndjson";

export async function getPlan(
  file?: File,
  onStatus?: (status: string) => void,
): Promise<Plan> {
  const res = await fetch(
    "/api/" + (file ? "audit" : "sample"),
    file
      ? {
          method: "POST",
          headers: { "Content-Type": "application/pdf", Accept: auditStream },
          body: file,
        }
      : {},
  );
  if (res.ok && res.headers.get("Content-Type") === auditStream && res.body) {
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    let pending = "";
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const lines = (pending + value).split("\n");
        pending = lines.pop() ?? "";
        for (const line of lines) {
          const event = JSON.parse(line);
          if (event.status) onStatus?.(event.status);
          if (event.error) throw Error(event.error);
          if (event.plan) return event.plan;
        }
      }
      throw Error("The advisor stopped before returning a plan. Please try again.");
    } finally {
      await reader.cancel().catch(() => {});
      reader.releaseLock();
    }
  }
  const data = await res.json().catch(() => null);
  if (!res.ok || !data)
    throw Error(data?.error || "The local advisor server is unavailable.");
  return data;
}
