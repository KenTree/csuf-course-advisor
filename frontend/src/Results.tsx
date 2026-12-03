import { useState } from "react";
import { Icon } from "./Icons";
import type { Course, Plan } from "./api";

const MAX_SEMESTER_UNITS = 18;

function uniqueCourses(courses: Course[]) {
  return [...new Map(courses.map((course) => [course.id, course])).values()];
}

function selectedRequirementCredit(
  requirement: Plan["requirements"][number],
  options: Plan["recommendations"],
) {
  const courses = [
    ...new Map(
      options
        .filter((option) => option.requirement_id === requirement.id)
        .flatMap((option) => option.courses)
        .map((course) => [course.id, course]),
    ).values(),
  ];
  const regular = courses.filter((course) => !course.lower_division_elective && !course.language_choice);
  const lowerDivision = courses.filter((course) => course.lower_division_elective);
  const language = courses.filter((course) => course.language_choice);
  return {
    units: semesterUnits(regular)
      + Math.min(requirement.lower_division_allowance, semesterUnits(lowerDivision))
      + Math.max(0, ...language.map((course) => course.units)),
    lab: courses.some((course) => course.satisfies_lab),
  };
}

function semesterUnits(courses: Course[]) {
  return uniqueCourses(courses).reduce((total, course) => total + course.units, 0);
}

export function Results({
  plan,
  sample,
  back,
}: {
  plan: Plan;
  sample: boolean;
  back: () => void;
}) {
  const [filter, setFilter] = useState("All"),
    [ids, setIds] = useState<number[]>([]);
  const [year, season] = plan.term.split("-");
  const semester = `${season === "spring" ? "Spring" : "Fall"} ${year}`;
  const startOver = (
    <button className="linkbtn" onClick={back}>
      Start over
    </button>
  );
  if (plan.requirements_covered) {
    return (
      <main className="panel choices">
        <h2>No additional course recommendations for {semester}</h2>
        {startOver}
      </main>
    );
  }
  const categories = [
    "All",
    ...new Set(plan.recommendations.map((x) => x.category)),
    ...(plan.ge ? ["GE"] : []),
  ];
  const priorities = [
    ...new Set([
      ...plan.recommendations.map((option) => option.priority),
      ...(plan.ge ? ["Suggested"] : []),
    ]),
  ];
  const semesterCourses = (options: number[]) =>
    uniqueCourses([...options.flatMap((i) => plan.recommendations[i].courses), ...plan.enrolled]);
  const scheduled = semesterCourses(ids);
  const selectedOptions = ids.map((i) => plan.recommendations[i]);
  const total = semesterUnits(scheduled);
  const fits = (courses: Course[], i: number) =>
    semesterUnits([...courses, ...plan.recommendations[i].courses]) <= MAX_SEMESTER_UNITS;
  const toggle = (i: number) => {
    setIds((prev) => {
      if (prev.includes(i)) return prev.filter((x) => x !== i);
      return fits(semesterCourses(prev), i) ? [...prev, i] : prev;
    });
  };
  return (
    <main className="results">
      <aside>
        <section className="panel side">
          <span className="eyebrow">
            <i /> {sample ? "Sample audit" : "Your audit"}
          </span>
          <h2>Filters</h2>
          <div className="chips">
            {categories.map((c) => (
              <button
                key={c}
                data-category={c}
                aria-pressed={filter === c}
                onClick={() => setFilter(c)}
              >
                {c}
              </button>
            ))}
            {priorities.map((priority) => (
              <button
                key={priority}
                data-priority={priority}
                aria-pressed={filter === priority}
                onClick={() => setFilter(priority)}
              >
                {priority}
              </button>
            ))}
          </div>
          <dl className="filter-key" aria-label="Recommendation key">
            <dt><span data-priority="Highly Suggested">Highly Suggested</span></dt>
            <dd>Applies to an open CS core or required math requirement.</dd>
            <dt><span data-priority="Suggested">Suggested</span></dt>
            <dd>Applies to an open elective, math and science, or GE requirement.</dd>
            <dt><span data-priority="Conditional">Conditional</span></dt>
            <dd>Depends on completing an in-progress prerequisite. Required lecture and lab bundles appear together on one card.</dd>
          </dl>
        </section>
        {plan.requirements?.length > 0 && (
          <section className="panel side">
            <h2>CS requirement progress</h2>
            <ul className="requirement-progress" aria-live="polite" aria-relevant="text">
              {plan.requirements.map((requirement) => {
                const selected = selectedRequirementCredit(requirement, selectedOptions);
                const left = Math.max(0, requirement.remaining - selected.units);
                const labRemaining = requirement.lab_due && !selected.lab;
                return (
                  <li key={requirement.id}>
                    <div>
                      <strong>{requirement.label}</strong>
                      <span className={left === 0 && !labRemaining ? "requirement-covered" : undefined}>
                        {left > 0
                          ? `${left} ${left === 1 ? "unit" : "units"} left`
                          : labRemaining
                            ? "Lab still needed"
                            : requirement.completed >= requirement.required
                                && !requirement.lab_due && !requirement.lab_in_progress
                              ? "Complete"
                              : "Projected complete"}
                      </span>
                    </div>
                    <small>
                      {requirement.completed} of {requirement.required} units completed
                      {requirement.in_progress > 0 && ` · ${requirement.in_progress} in progress`}
                      {selected.units > 0 && ` · ${selected.units} selected`}
                    </small>
                    {labRemaining && left > 0 && <small>Lab still needed</small>}
                  </li>
                );
              })}
            </ul>
          </section>
        )}
        {plan.ge && (
          <section className="panel side">
            <h2>General education progress</h2>
            {plan.ge_units ? (
              <ul className="requirement-progress">
                <li>
                  <div>
                    <strong>
                      {plan.ge_units.remaining > 0
                        ? `${plan.ge_units.remaining} ${plan.ge_units.remaining === 1 ? "unit" : "units"} left`
                        : "GE unit minimum met"}
                    </strong>
                  </div>
                  <small>{plan.ge_units.earned} of {plan.ge_units.required} units earned</small>
                  {plan.ge_units.remaining === 0 && <small>A GE area still needs to be completed.</small>}
                </li>
              </ul>
            ) : (
              <p>GE requirements remain. The audit’s GE unit total could not be verified.</p>
            )}
          </section>
        )}
        <section className="panel side">
          <h2>Your semester</h2>
          {scheduled.map((c) => (
            <p key={c.id}>
              <b>{c.id}</b> · {c.name}{" "}
              <small>
                {plan.enrolled.includes(c) ? "Enrolled" : "Selected"}
              </small>
            </p>
          ))}
          {total === 0 && <p>Select a course to start planning.</p>}
          <div className="total">
            <b>{total} / {MAX_SEMESTER_UNITS} units</b>
            <small>Semester total</small>
          </div>
        </section>
      </aside>
      <section className="panel choices">
        <div className="controls">
          <span className="eyebrow">
            <i />
            {semester}
          </span>
          {startOver}
        </div>
        <h2>Eligible course options</h2>
        {plan.warnings.map((w) => (
          <p className="notice" key={w}>
            {w}
          </p>
        ))}
        {plan.recommendations.map((o, i) => {
          if (filter !== "All" && filter !== o.category && filter !== o.priority) return null;
          const selected = ids.includes(i);
          const overLimit = !selected && !fits(scheduled, i);
          const descriptions = o.courses.filter((course) => course.description);
          return (
            <article className="course-option" data-category={o.category} key={i}>
              <button
                className="course"
                aria-pressed={selected}
                disabled={overLimit}
                onClick={() => toggle(i)}
              >
                <span>
                  <span className="course-tags">
                    <small data-priority={o.priority}>{o.priority}</small>
                    <small data-category={o.category}>{o.category}</small>
                    {o.conditional && <small data-priority="Conditional">Conditional</small>}
                  </span>
                  {o.courses.map((c) => (
                    <strong key={c.id}>
                      {c.id} · {c.name}
                    </strong>
                  ))}
                  <small>
                    {o.courses.reduce((s, c) => s + c.units, 0)} units
                    {overLimit && " · Exceeds the 18-unit limit"}
                  </small>
                </span>
                <Icon name={selected ? "check" : "plus"} />
              </button>
              {descriptions.length > 0 && (
                <details className="course-description">
                  <summary>{o.courses.length > 1 ? "Course descriptions" : "Course description"}</summary>
                  {descriptions.map((course) => (
                    <p key={course.id}>
                      {o.courses.length > 1 && <strong>{course.id} · {course.name} </strong>}
                      {course.description}
                    </p>
                  ))}
                </details>
              )}
            </article>
          );
        })}
        {plan.ge && ["GE", "All", "Suggested"].includes(filter) && (
          <article className="course-option ge-option" data-category="GE">
            <span className="course-tags">
              <small data-priority="Suggested">Suggested</small>
              <small data-category="GE">GE</small>
            </span>
            <p>1 General Education course</p>
          </article>
        )}
        {!plan.recommendations.length && !plan.ge && (
          <p>No additional courses suggested for this term.</p>
        )}
      </section>
    </main>
  );
}
