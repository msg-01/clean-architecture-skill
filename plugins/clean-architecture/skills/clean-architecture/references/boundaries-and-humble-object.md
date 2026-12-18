# Clean Architecture: The Dependency Rule, Boundaries, Policy vs. Detail, and the Humble Object Pattern

*A study reference based on Robert C. Martin's* Clean Architecture: A Craftsman's Guide to Software Structure and Design *(Prentice Hall, 2017), synthesized from the book's core arguments and cross-checked against community summaries (see References).*

---

## 1. The Big Picture: Concentric Circles

Uncle Bob's architecture diagram is a set of nested circles. Moving inward, each ring is more abstract and more "policy"-oriented; the outer rings are mechanism — concrete, detailed, and volatile. A circle located further inside has no knowledge of anything in the circles outside it, and data structures that the inner circles don't need are defined only in the outer circles.

The typical four rings, outside-in:

1. **Frameworks & Drivers** — web frameworks, DB drivers, UI toolkits, devices. The messy outer world.
2. **Interface Adapters** — controllers, presenters, gateways. Converts data between the format convenient for use cases/entities and the format convenient for external agencies (DB, web, etc.).
3. **Use Cases** — application-specific business rules; orchestrates the flow of data to and from entities.
4. **Entities** — enterprise-wide business rules, the most stable, most abstract policy in the system.

---

## 2. The Dependency Rule

This is the load-bearing rule of the entire architecture:

> Source code dependencies must always point **inward**, toward higher-level policies — never outward, toward lower-level details.

Nothing in an inner circle may know anything about an outer circle: not a class name, not a method signature, not even that a particular framework exists.

A subtlety worth internalizing: this isn't only about "which class calls which." All dependencies cross boundary lines pointing toward the higher-level policy. *Using* relationships (open arrows) point with the flow of runtime control; *inheritance* relationships (closed arrows) point against it. This is how control can flow outward at runtime (e.g., into a database) while the source-code dependency still points inward — you invert the dependency by defining the interface on the inside and implementing it on the outside. This is architectural Dependency Inversion, applied deliberately at every boundary.

---

## 3. Policy vs. Detail

**Policy** = business rules. The *what* and *why* of the system — the logic that doesn't change just because you swapped React for Vue, or Postgres for MongoDB.

**Detail** = anything replaceable: the database, the web framework, the UI, third-party libraries, even the OS.

The book's central warning is that details must never leak upward into policy. A concrete mechanism for how this leakage actually happens in practice: if a database-access library hands your code a convenient row or record structure, that structure should be translated into a common, boundary-owned format *before* it's used by a higher-level component. If it isn't, and the library changes one day, the higher-level component is now forced to change too — the dependency arrow has effectively been reversed. This is not an abstract violation; it's the literal mechanism by which "detail" leakage breaks architectures.

Frameworks get the same treatment. A framework is a detail plugged in at the outer edge — never something business rules are built *around*. If use-case code imports the web framework's request/response objects, or entities inherit from an ORM's base class, the dependency arrow now points the wrong way, and the framework has effectively become the architecture instead of a replaceable detail sitting outside it.

---

## 4. How to Draw Boundaries (and When)

A boundary is a line drawn between things that change for different reasons — classically, between policy and detail, or between something hard to test and something easy to test. Drawing one means creating interfaces at the seam so dependencies can be inverted across it.

Full boundaries aren't free, though. The guidance is to implement a boundary only when the cost of implementing it is less than the cost of ignoring it. A full-blown boundary requires polymorphic interfaces on both sides, matching input/output data structures, and independent dependency management for each side — expensive to build and expensive to maintain.

Because of that cost, the book proposes **Partial Boundaries** as a middle ground: build all the pieces as if the system will eventually be split — interfaces, input/output structures, and so on — but hold off on actually separating them into independently compiled or deployed components. Everything stays in one deployable unit for now, with the seam already in place, ready to be split later once the cost of ignoring the boundary finally exceeds the cost of building it out fully.

**Where `main()` fits:** it's treated as the entry point and overseer — described as "the ultimate detail," the lowest-level policy in the entire system, on which nothing but the OS depends. Its job is to construct everything (factories, DI wiring, global configuration) and then step out of the way. Because it's just a detail, you can have multiple versions of `main` for Dev/Prod/Test — `main` is essentially a plugin.

**Where tests fit:** they occupy their own outermost ring on the diagram, following the Dependency Rule by pointing inward like everything else — but nothing in the system should ever depend on the tests themselves.

---

## 5. The Humble Object Pattern

This is the pattern that actually *implements* boundaries in practice, especially around logic that's painful to unit test — GUIs, databases, external services, hardware.

**Core idea:** split a hard-to-test behavior into two pieces:
- A **humble object** — contains only the barest, unavoidably hard-to-test logic (rendering, raw I/O, framework calls). It's kept so simple it's often not unit-tested at all.
- A **testable counterpart** — contains everything that *can* reasonably be unit tested, deliberately stripped out of the humble object.

### Classic example: Presenter / View

- The **View** is the humble half. It takes already-formatted data and displays it — no processing, no logic. It's dumb enough that it typically isn't automatically tested.
- The **Presenter** is the testable half. Its job is to accept data from the application and format it for presentation, so the View only has to display it verbatim (e.g., handing the Presenter a raw `Date` object and having it return the exact string the View should print).

### The same shape shows up elsewhere

- **Gateways** at the database boundary — the interface is owned/defined by the inner circle (use cases); the outer circle (DB-specific code) implements it.
- **ORMs** — an ORM is itself a form of Humble Object, forming the boundary between the gateway interface and the actual database engine.
- **External service adapters** — a data-transformation proxy takes data from the application, formats it, and hands it off to the external service; the same happens symmetrically in reverse for incoming data.

### Why it matters

Using the Humble Object pattern at architectural boundaries substantially increases the testability of the entire system, because the framework/IO-entangled code is pulled into a thin, deliberately-untested shell, while everything with actual logic remains free of that entanglement and fully testable.

### An important distinction

Not every inner-circle class is "humble," and not every humble object is at the innermost layer. Use-case interactors, for example, are *not* humble — they encapsulate application-specific business rules — but despite not being humble, they remain fully testable. Humility isn't about which ring a class sits in; it's specifically about being unavoidably entangled with a detail (a framework, a screen, a socket) versus being pure logic that doesn't need one.

---

## 6. Tying It Together

| Concept | What it answers |
|---|---|
| **Dependency Rule** | Which *direction* dependencies must point (always inward) |
| **Policy vs. Detail** | *What* belongs on which side of that line |
| **Boundaries** | The physical/interface seams drawn at policy↔detail transitions, sized cost-consciously (full or partial) |
| **Humble Object** | The concrete technique for building a boundary around anything unavoidably hard to test |

The Dependency Rule sets the direction. Policy vs. Detail sets the content. Boundaries are where you draw the line. The Humble Object pattern is how you actually build that line so the untestable, framework-bound sliver stays thin and isolated, while the logic that matters stays clean, testable, and ignorant of the outside world.

---

## References

1. Martin, Robert C. *Clean Architecture: A Craftsman's Guide to Software Structure and Design.* Prentice Hall, 2017. (Primary source — Part V: Architecture, and the chapter "Boundary Anatomy" / "The Humble Object Pattern.")
2. Coding Blocks Podcast — ["Clean Architecture – What is the Humble Object Pattern?"](https://www.codingblocks.net/podcast/clean-architecture-what-is-the-humble-object-pattern/)
3. Valdivia Jr., Lino — ["'Clean Architecture', cliffsnoted (Part 3)"](https://medium.com/@lagalag/clean-architecture-cliffsnoted-part-3-d94d0872e3b), Medium.
4. Coding Blocks (DEV Community) — ["76. Clean Architecture – What is the Humble Object Pattern?"](https://dev.to/codingblocks/76-clean-architecture--what-is-the-humble-object-pattern)
5. Rodriguez, Sergio — [clean-architecture summary repo, Part 5.2: Architecture](https://github.com/serodriguez68/clean-architecture/blob/master/part-5-2-architecture.md), GitHub.
6. Aydın, Muhammed Ali — ["Clean Architecture -> PART V: Architecture"](https://medium.com/@mammimia/clean-architecture-part-iv-architecture-5eee3cb5656a), Medium.
7. ["Some notes from my reading of Clean Architecture book (from Part V on)"](https://gist.github.com/batusa/67eee451bfcbceb5c7a63cd43b988b64), GitHub Gist.
8. Herrera, Ignacio — [clean_architecture repo, Humble Objects README](https://github.com/herrera-ignacio/clean_architecture/blob/master/architecture/humble-objects/README.md), GitHub.
9. Wu, Jordan — ["Clean Architecture - A Craftsman's Guide To Software Structure And Design" (book notes)](https://jordanspencerwu.github.io/books/clean-architecture/).
10. Turan, Ibrahim — ["Clean Architecture in Modern Frontend Development: A Comprehensive Guide"](https://dev.to/_ibrahimturan/clean-architecture-in-modern-frontend-development-a-comprehensive-guide-hpp), DEV Community.
