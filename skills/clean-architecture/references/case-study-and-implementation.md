# Clean Architecture: Case Study & Real-World Implementation

*A reference guide to Chapter 33 ("Case Study: Video Sales"), Chapter 34 ("The Missing Chapter"), and how both ideas show up in real codebases.*

Source book: **Clean Architecture: A Craftsman's Guide to Software Structure and Design**, Robert C. Martin, Pearson (Robert C. Martin Series), published September 10, 2017. ISBN-13: 9780134494166. 432 pages. [1][6]

---

## 1. Where this fits in the book

The two chapters this guide covers sit at the very end of the book's main content (Part VI: Details), right before the appendix:

| Chapter | Title | Approx. pages |
|---|---|---|
| 33 | Case Study: Video Sales | 297–302 |
| 34 | The Missing Chapter (guest chapter by Simon Brown) | 303–321 |

Chapter 33's subsections are: *The Product*, *Use Case Analysis*, *Component Architecture*, *Dependency Management*, *Conclusion*. Chapter 34's subsections are: *Package by Layer*, *Package by Feature*, *Ports and Adapters*, *Package by Component*, *The Devil Is in the Implementation Details*, *Organization versus Encapsulation*, *Other Decoupling Modes*, *Conclusion: The Missing Advice*. [5][6]

Together they're the most "hands-on" part of the book: everything before them is principles and diagrams; these two chapters are where Martin (and guest author Brown) try to show what the principles look like in an actual application and an actual file tree.

---

## 2. Chapter 33 — Case Study: Video Sales

### 2.1 The scenario

Martin works through designing a piece of software that sells videos — the example is closely modeled on the business his own company, Clean Coders, runs (selling programming training videos online). [2] It's the book's one attempt at a full worked example rather than an isolated diagram.

### 2.2 Step 1 — Identify the actors and use cases

The starting point is always "who changes this system, and why." Following the Single Responsibility Principle, each **actor** is treated as a distinct source of potential change: a change requested by one actor should never force a change to code that serves a different actor. [2]

For a video-sales system this typically produces actors such as:
- An **administrator**, who manages the video catalog
- An **unauthenticated (free) viewer**, who can browse a limited catalog
- A **paying subscriber**, who can watch full videos
- A **billing/finance** actor, who handles subscriptions and payments

Each of these becomes the seed for one or more use cases.

### 2.3 Step 2 — Draw the use case diagram, including abstract use cases

Martin introduces the idea of an **abstract use case**: a use case that defines a general policy without fully specifying it, expecting a more concrete use case to fill in the details later. [2] In the video-sales example, something like "View Catalog" starts out abstract, then splits into two concrete versions — one for free viewers (limited results, upsell prompts) and one for subscribers (full catalog, no upsell) — each inheriting the shared policy from the abstract use case.

This is essentially applying the Open-Closed Principle at the use-case level: the general rule is closed for modification, but open for the specific viewer types to extend.

### 2.4 Step 3 — Draw component architecture and boundaries

Once the use cases are laid out, the chapter draws architectural boundaries around them. Double lines in the diagrams mark these boundaries, and the layout deliberately separates **Views**, **Presenters**, **Interactors**, and **Controllers** into distinct components. [2] The dependency arrows are drawn so they point inward — toward the use cases and entities — never outward toward the UI or database, which is the Dependency Rule the rest of the book has been building toward.

A notable detail: the "abstract use case" idea from Step 2 reappears here as special, separate components for things like the Catalog View and Catalog Presenter, showing how an abstract use case is given concrete architectural representation rather than just existing as a diagram note. [2]

### 2.5 Step 4 — Dependency management

The final piece is wiring it all together: where does the `main` component sit, and how does it connect the outer, detail-heavy components (frameworks, database access) to the inner, policy-heavy ones (entities, use cases) without letting the inner components know the outer ones exist? This is standard dependency injection applied at the architectural level — `main` is the one place in the system allowed to know about everything.

### 2.6 How this chapter is generally received

It's worth knowing this chapter draws real criticism. A common complaint is that the video-sales example feels somewhat artificial as a "hands-on, real-life" case study, and that it argues for boundaries between technical layers without directly addressing feature-based (vertical-slice) boundaries — which some readers see as in tension with Martin's own "Screaming Architecture" idea from earlier in the book (the notion that a codebase's top-level structure should announce its use cases, not its framework). [4]

---

## 3. Chapter 34 — The Missing Chapter (Simon Brown)

### 3.1 Why this chapter exists

Chapter 34 is a guest chapter, written by Simon Brown (creator of the C4 model for software architecture diagrams), and it deliberately steps back from Clean Architecture's circle diagram to address a much more mundane but critical question: once you've decided on an architecture, how do you actually organize files and packages so the code enforces it? [7] Brown's broader argument — developed on his own blog and conference talks well before the book existed — is that most teams flip-flop between horizontal ("package by layer") and vertical ("package by feature") organization and are unsatisfied with both. [9]

The chapter walks through four concrete strategies, using a "customers viewing their order status" example for an online bookstore. [8]

### 3.2 Package by layer

The traditional horizontal split: a `controllers` package, a `services` package, a `repositories` package, and so on — organizing code by *what it technically is* rather than *what it does*. It's the default most tutorials teach and most teams start with. [10] Its weakness: nothing stops any class in any layer from reaching into any other layer, so it doesn't actually enforce the Dependency Rule — it just organizes by convention.

### 3.3 Package by feature

The vertical alternative: everything related to one feature (its controller, its business logic, its data access) lives together in one package. This improves cohesion — related code is easy to find — but still has no built-in encapsulation. Nothing stops another feature's code from reaching in and using another feature's internals directly.

### 3.4 Ports and adapters (hexagonal-style)

A more explicit split between an "inside" (the domain/business logic) and an "outside" (infrastructure — UI, database, third-party integrations), with one governing rule: outside code may depend on inside code, but never the reverse. [10] This is architecturally closer to Clean Architecture's own Dependency Rule, just expressed with two zones instead of four concentric rings.

### 3.5 Package by component (Brown's recommended approach)

Brown's central argument is that **components** — not layers, not features — are the natural unit for organizing code, because a component represents a complete business capability with its own well-defined interface, rather than a purely technical slice. [11][12] Practically, this means:

- Bundling everything a component needs (its controller, business logic, and data access) into one package
- Using the host language's own visibility rules — for example, Java's default package-private access modifier — to hide the component's internal classes and expose only a small public interface [9]

The payoff is that the *compiler* enforces the boundary instead of relying on developer discipline or code review. In Java specifically, this makes it a compile error for another component to reach into your internals, the same way Clean Architecture's Dependency Rule would in theory forbid it. [9]

### 3.6 The chapter's core thesis

The point Brown keeps returning to, and the one most frequently quoted by people summarizing this chapter since: **Clean Architecture is not a folder structure — it's a statement about the direction of source-code dependencies.** Treating the famous concentric-circle diagram as a literal directory layout (an `entities/` folder, a `usecases/` folder, and so on) misses what the diagram is actually arguing for. [11][12]

---

## 4. Real-world implementations

Once you look past the book, the tension between "package by layer" and "package by component" (or feature) is the fault line running through most public Clean Architecture repositories. A sampling across languages:

### Java
`aminHosseini63/clean-architecture-example` structures every module using package by component exactly as Brown describes — leaning on Java's default package-private access so a component's internals genuinely cannot be reached from outside its package — and organizes top-level packages around domain terms rather than technical ones, in the spirit of Martin's "Screaming Architecture" idea. [13]

### .NET
Templates like `fgilde/CleanArchitectureBase` and `amantinband/clean-architecture` tend to go the other direction, using package by layer at the *solution* level — separate `Domain`, `Application`, `Infrastructure`, and `WebAPI`/`API` projects — with the compiler enforcing the Dependency Rule through project references (a project can't reference a project that would create a cycle) rather than through access modifiers. [14][15]

### React / JavaScript
`eduardomoroni/react-clean-architecture` splits a shared `core` folder into `entities`, `useCases`, `adapters`, and `frameworks`, then keeps `web` and `native` delivery targets as siblings outside `core` — a fairly literal translation of the concentric-circle diagram into folders, shared across two different front-end targets. [16]

### Python
`CJHwong/py-clean-architecture-examples` takes the literal-translation approach further, mapping folders directly onto the four classic rings (entities, use cases, interface adapters, frameworks & drivers) and using a tool called Import Linter in a pre-commit hook, so a dependency pointing the wrong direction fails the build automatically rather than relying on discipline. [17]

### Flutter / Mobile
A simpler three-folder pattern recurs often in mobile apps, e.g. `AnnaPS/CleanArchitectureFlutter`: `data` (models, repositories, services), `domain` (one use case per file), and `presentation` (providers, pages, widgets), plus a small dependency-injection folder wiring the layers together. [18]

### Kotlin
`maarten-vandeperre/clean-architecture-software-sample-project` uses a Kotlin implementation specifically to compare Spring Boot and Quarkus side by side, and to demonstrate extracting a microservice or serverless function out of a monolith built this way — a good example of package-by-component paying off when a component later needs to be pulled out entirely. [19]

### The common thread

Nobody agrees on folder *names*, but nearly every serious implementation agrees on the one rule the book actually cares about: **source-code dependencies only point inward, toward business rules — never outward, toward frameworks or delivery mechanisms.** Chapter 33 tries to demonstrate that through a worked example; Chapter 34 tries to make it concrete at the file-system level; the real-world repos above are what happens when different teams, in different languages, try to enforce the same rule with the tools their language actually gives them.

---

## 5. Sources

1. Booktopia — [Clean Architecture by Robert Martin, ISBN 9780134494166](https://www.booktopia.com.au/clean-architecture-robert-martin/book/9780134494166.html)
2. GitHub (aza0092) — [Clean-Architecture-Notes, personal notes on the book](https://github.com/aza0092/Clean-Architecture-Notes)
3. InformIT — [Clean Architecture: A Craftsman's Guide, table of contents](https://www.informit.com/store/clean-architecture-a-craftsmans-guide-to-software-structure-9780134494326)
4. reflectoring.io — [Book Review: Clean Architecture by Robert C. Martin](https://reflectoring.io/book-review-clean-architecture/)
5. Lavoisier — [Clean Architecture, Martin Robert — full table of contents](http://www.lavoisier.eu/books/other/clean-architecture/description_4165625)
6. InformIT — publication details
7. O'Reilly — [Clean Architecture, Chapter 34 preview page](https://www.oreilly.com/library/view/clean-architecture-a/9780134494272/ch34.xhtml)
8. O'Reilly — same, bookstore/order-status example reference
9. blog.ttulka.com — [Package by Component with Clean Modules in Java](https://blog.ttulka.com/package-by-component-with-clean-modules-in-java/)
10. Jeroen Reijn — [Book review: Clean Architecture](https://www.jeroenreijn.com/2018/07/book-review-clean-architecture.html)
11. Milan Jovanović — [Clean Architecture: The Missing Chapter (blog)](https://www.milanjovanovic.tech/blog/clean-architecture-the-missing-chapter)
12. Milan Jovanović — [Clean Architecture: The Missing Chapter (Medium)](https://medium.com/@MilanJovanovicTech/clean-architecture-the-missing-chapter-558f41802356)
13. GitHub (aminHosseini63) — [clean-architecture-example (Java)](https://github.com/aminHosseini63/clean-architecture-example)
14. GitHub (fgilde) — [CleanArchitectureBase (.NET)](https://github.com/fgilde/CleanArchitectureBase)
15. GitHub (amantinband) — [clean-architecture (.NET template)](https://github.com/amantinband/clean-architecture)
16. GitHub (eduardomoroni) — [react-clean-architecture](https://github.com/eduardomoroni/react-clean-architecture)
17. GitHub (CJHwong) — [py-clean-architecture-examples](https://github.com/CJHwong/py-clean-architecture-examples)
18. GitHub (AnnaPS) — [CleanArchitectureFlutter](https://github.com/AnnaPS/CleanArchitectureFlutter)
19. GitHub (maarten-vandeperre) — [clean-architecture-software-sample-project (Kotlin)](https://github.com/maarten-vandeperre/clean-architecture-software-sample-project)
20. Simon Brown — [Modular monolith and "package by component"](https://simonbrown.je/modular-monolith/)

*Note: this document paraphrases and summarizes the book's structure and ideas; it does not reproduce the book's text. For the original wording, see the book itself or the O'Reilly preview linked above.*
