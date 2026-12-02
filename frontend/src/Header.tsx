import { Icon } from "./Icons";
export function Header({ results }: { results: boolean }) {
  return (
    <>
      <header>
        <span className="seal">
          <Icon name="book" size={19} />
        </span>
        <strong>Fullerton</strong>
        <span className="divider" />
        Computer Science<span className="catalog">Catalog 2026–27</span>
      </header>
      <section className="mast">
        <h1>
          <span className="orange">CSUF</span> Course Advisor
        </h1>
        <p>
          {results
            ? "Your next-semester course planner."
            : "Next-semester planning for Computer Science majors."}
        </p>
      </section>
    </>
  );
}
