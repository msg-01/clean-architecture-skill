# SOLID Principles in *Clean Architecture* (Robert C. Martin)

A full walkthrough of Part III, "Design Principles" (Chapters 7–11) of *Clean Architecture: A Craftsman's Guide to Software Structure and Design* (Prentice Hall, 2017).

---

## Where SOLID fits in the book

Martin opens Part III with a foundation-metaphor: clean code is the brick, SOLID is what keeps well-made bricks from turning into a mess when you assemble them into walls. SOLID operates at the **mid-level** — the level of classes and modules and how they connect to each other — not at the level of individual functions (that's *Clean Code* territory) and not at the level of components or whole systems (that's Parts IV–V of this book).

Three things are worth knowing before diving into the five principles:

- **SOLID is not OOP-specific.** Martin treats a "module" as any grouping of functions and data, whatever the language calls it — a class, a file, a namespace. The principles are about arrangement and dependency direction, not about `class` keywords.
- **The five principles share one goal.** Produce mid-level structures that (1) tolerate change, (2) are easy to understand, and (3) form the basis of components reusable across systems.
- **Each principle is being reframed for architecture.** This is the book's whole angle: SOLID isn't repeated from *Clean Code* as a refresher — each chapter takes the familiar class-level rule and asks what it implies for the boundaries and dependencies of a whole system.

The chapters, in order: **Ch. 7 SRP → Ch. 8 OCP → Ch. 9 LSP → Ch. 10 ISP → Ch. 11 DIP.**

---

## S — Single Responsibility Principle (Chapter 7)

### The common misreading
Most developers recite SRP as "a module should do one thing." Martin is explicit that this is *not* the principle — that's a different, lower-level rule about functions (a function should do one thing), and it still holds, but it isn't SRP.

### The actual definition
> A module should have one, and only one, **reason to change**.

The key move is defining "reason to change" as an **actor** — a person or group of stakeholders who would want a particular change made. From there Martin restates the principle more precisely:

> A module should be responsible to one, and only one, actor.

The problem SRP addresses isn't modules doing "too much." It's modules whose code serves *multiple actors* sitting too close together, so that a change requested by one actor risks breaking behavior another actor depends on.

### The book's running example: the `Employee` class
Martin uses a payroll `Employee` class with three methods to illustrate the failure mode:
- `calculatePay()` — owned by Accounting, governed by the CFO
- `reportHours()` — owned by HR/Operations, governed by the COO
- `save()` — owned by the DBAs, governed by whoever owns the schema

Each method answers to a different actor and changes for a different reason, even though all three live in one class. Two concrete symptoms follow from this:

1. **Accidental duplication** — logic shared by two of the methods (e.g., a helper both `calculatePay` and `reportHours` call) gets changed for one actor's purposes and silently breaks behavior the other actor depended on, because they *looked* like the same responsibility but weren't.
2. **Merge conflicts** — an engineer working on the CTO's behalf edits the class for a `save()` change while another engineer, working for the COO, simultaneously edits it for a `reportHours()` change. Neither knows about the other's change; the merge is a collision between two actors who had no reason to be touching the same file.

### The fix
Every solution Martin offers involves separating the actor-specific code into different classes, then reuniting them behind a simple facade (or a plain class that just delegates) so callers still have one place to call into.

### Architectural echo
At the component level in Part IV, SRP resurfaces as the **Common Closure Principle**: gather into the same component the classes that change for the same reasons, and keep apart the classes that change for different reasons.

---

## O — Open-Closed Principle (Chapter 8)

Originally coined by Bertrand Meyer in 1988. Martin's formulation:

> A software artifact should be **open for extension** but **closed for modification**.

In other words: if adding a reasonable new feature requires touching a large volume of existing, already-working code, that's not a feature failure — it's an *architecture* failure.

### The thought experiment
Martin walks through a system that displays a financial summary on screen and then needs to grow a second output: a printable, negative-numbers-in-parentheses report. The point of the exercise is to ask: how much of the *existing* code has to change to add this? In a well-architected system, the answer should be close to zero.

### How the book actually achieves this
Three ideas, building on each other:

1. **Separate what changes for different reasons into components.** This is SRP applied one level up — group by reason-to-change, not just by class.
2. **Build a protection hierarchy.** Decide which components most need shielding from the churn of the others, and orient dependencies so that the more volatile, detail-heavy components (views, presentation formatting) are the ones left exposed to change, while business rules sit protected at the center.
3. **Use Dependency Inversion to bend the arrows.** Sometimes the natural flow of *execution* doesn't match the desired flow of *protection* — e.g., a report generator needs data that lives in a database, which is a "lower-level" detail. Martin's example introduces an interface (something like a `FinancialDataGateway` on the data side) so the high-level generator depends only on an abstraction it defines, and the concrete database code depends on that abstraction instead of the other way around.

Diagrammatically, this is why "arrows point at what you want to protect" — a using-relationship or an inheritance arrow pointed *toward* a module means that module is insulated from changes in whatever points at it.

### Information hiding
Martin also ties OCP to information hiding: components should only expose what other components genuinely need, because hiding internal details is itself a form of protecting a module from being modified whenever some outside implementation detail shifts. This is where OCP and ISP start to overlap.

---

## L — Liskov Substitution Principle (Chapter 9)

Named for Barbara Liskov's original 1988 definition around type substitutability. Martin's chapter has an unusual arc: it starts with the classic, narrow, inheritance-focused reading, then argues the principle has outgrown that reading.

### Classic reading: guiding the use of inheritance
LSP originally answers the question "when is it safe to subclass?" A subtype should be substitutable for its base type without the calling code needing to know or care which one it actually got. Martin illustrates the canonical failure with the **Square/Rectangle problem**: a `Square` that inherits from `Rectangle` looks reasonable until code that resizes a `Rectangle`'s width and height independently gets a `Square` instead — the substitution silently breaks the caller's assumptions, even though the type hierarchy is "correct" in a naive sense.

### The broader reading: LSP as an architectural principle
Martin's real point in this chapter is that LSP has grown past inheritance entirely. He generalizes "substitutable" to mean **any two implementations that are interchangeable behind a shared interface**, including:
- statically typed interfaces in languages like Java,
- dynamically typed objects (e.g., Ruby) that just happen to expose the same method signatures,
- and — notably — **sets of web services responding to the same REST contract.**

Any situation where a caller depends on a well-defined interface and expects to be able to swap the implementation behind it without changing its own code is now LSP's territory.

### Recognizing a violation
The telltale symptom is type-checking creeping into the caller:

```
if something.name == 'acme.com'
  # special-case formatting or parameters for acme
else
  # the agreed-upon interface call for everyone else
end
```

Martin's example (built around dispatching a taxi/car service through interchangeable map or address-formatting providers) shows how one provider that can't quite honor the shared contract forces every caller to know about that one exception — which is exactly the kind of "extra mechanism" pollution he warns violations can cause at the architecture level.

### A pragmatic fix
Where you can't avoid a provider that doesn't comply, push the *difference* into configuration data rather than into conditional code — e.g., a lookup table mapping a provider's identifier to its dispatch/format string, so callers still go through one code path and the irregularity lives in data, not logic.

---

## I — Interface Segregation Principle (Chapter 10)

> Clients should not be forced to depend on things they do not use.

### At the language level
Martin first frames ISP as a *statically typed language* problem: if a class implements a fat interface and a client only needs one method off it, recompiling that interface for an unrelated reason forces recompilation (and often redeployment) of every client — even the ones that never touch the method that changed. Dynamically typed languages mostly sidestep this because there's no compile-time dependency on the interface's full shape, which is part of why Martin considers them inherently more loosely coupled in this specific respect.

### At the architectural level
Martin generalizes past the compiler concern: depending on *any* module, library, or framework that carries more than what you actually need is a liability regardless of language, because you inherit that dependency's baggage — its own dependencies, its own reasons to change, its own bugs — even for the 90% of it you never call.

### Architectural echo
At the component level this becomes the **Common Reuse Principle**: don't force the users of your component to depend on things they don't need — essentially ISP applied to whole components/packages instead of individual interfaces.

---

## D — Dependency Inversion Principle (Chapter 11)

This is the principle Martin treats as load-bearing for the entire book — it's what later becomes **the Dependency Rule** governing the concentric-circle diagram that gives *Clean Architecture* its name.

### The core statement
> Source code dependencies should point only toward abstractions, never toward concrete implementations.

In statically typed languages that means depending on interfaces and abstract classes, not concrete classes. In dynamic languages, where "abstraction" is fuzzier, Martin reframes it as: depend on the *methods* another object exposes, not on the fact that it's an instance of one particular concrete class.

### Why it matters
When code depends on a stable abstraction, a change to that abstraction guarantees every concrete implementation gets updated to match — but a change to one concrete implementation doesn't ripple out to the abstraction or to any other code that depends on it. That asymmetry is the entire value of the principle: it lets you change details (databases, frameworks, UI) without touching policy (business rules), and vice versa.

### The nuance: you can't eliminate every concrete dependency
Martin is careful to note DIP isn't absolute. Every system eventually touches something concrete — you cannot instantiate an abstraction. The distinction that matters is **volatility**: depending on a stable, unlikely-to-change concretion (a language's own standard library class, say) is harmless. The principle is really about avoiding dependencies on **volatile** concretions — the parts of the system still under active development and most likely to change.

### Three coding practices the book recommends
1. **Don't refer directly to volatile concrete classes.** Depend on the abstraction instead — this is what forces the use of **Abstract Factories**: a small, stable interface for *creating* an object, so high-level code can request an instance without knowing (or depending on) the concrete class doing the actual construction. The boundary between the abstract factory interface and its concrete implementation becomes an explicit architectural boundary.
2. **Don't derive from volatile concrete classes.** Inheritance is a particularly strong, hard-to-undo form of source code dependency — extending a class you don't control chains you to all its future changes.
3. **Don't override concrete functions.** Overriding a method that already has an implementation usually signals an underlying interface should have been abstract there in the first place; it's a sign the dependency structure needs rethinking rather than patching.

### Stable Abstractions and Concrete Components
The chapter closes by connecting DIP forward into Part IV's component principles: interfaces belong in **stable** components that change rarely, and volatile, frequently-changing concrete implementations get pushed out into their own, separately deployable **concrete components** — which is precisely the plugin-style architecture (Controller → Interactor → Presenter behind interfaces, with the Database and Web as replaceable details) that the rest of the book builds toward.

---

## How the five principles connect

Martin's own framing, echoed by several readers of the book, is architectural rather than additive: SOLID tells you how to arrange bricks into walls and rooms; the **component principles** (Part IV — Reuse/Release Equivalence, Common Closure, Common Reuse, and the coupling principles) tell you how to arrange those rooms into buildings. Concretely:

| Class-level principle (Part III) | Its component-level echo (Part IV) |
|---|---|
| Single Responsibility Principle | Common Closure Principle |
| Interface Segregation Principle | Common Reuse Principle |
| Dependency Inversion Principle | Stable Abstractions Principle |

And Dependency Inversion specifically is the seed of the **Dependency Rule** that defines *Clean Architecture* itself in Part V: source code dependencies can only point inward, toward higher-level policy, and never outward toward lower-level detail — the same "point the arrow at what you want to protect" logic from the OCP chapter, now applied to the whole system.

---

## References

1. Martin, Robert C. *Clean Architecture: A Craftsman's Guide to Software Structure and Design.* Prentice Hall, 2017. — Table of contents and chapter/page structure: [O'Reilly Learning Platform](https://www.oreilly.com/library/view/clean-architecture-a/9780134494272/), [InformIT](https://www.informit.com/store/clean-architecture-a-craftsmans-guide-to-software-structure-9780134494166), [Pearson eLibrary](https://elibrary.pearson.de/book/99.150005/9780134494333)
2. Rodriguez, Sergio. "Part III — Design Principles" (detailed chapter-by-chapter summary of the book). *clean-architecture* repository. [GitHub](https://github.com/serodriguez68/clean-architecture/blob/master/part-3-design-principles.md)
3. Chapter 8, "OCP: The Open-Closed Principle" (financial report thought experiment). [O'Reilly](https://www.oreilly.com/library/view/clean-architecture-a/9780134494272/ch8.xhtml); summary: [Bookey](https://www.bookey.app/book/clean-architecture)
4. Chapter 9, "LSP: The Liskov Substitution Principle" (License class example, Square/Rectangle problem). [O'Reilly](https://www.oreilly.com/library/view/clean-architecture-a/9780134494272/ch9.xhtml)
5. "Single Responsibility Principle — do you know the real one?" — discussion of the book's actor-based redefinition of SRP. [E4developer](https://www.e4developer.com/2018/10/04/single-responsibility-principle-do-you-know-the-real-one/)
6. "Uncle Bob on the Single Responsibility Principle" — Martin's own commentary referencing Chapters 7–11 of the book. [GitHub Gist](https://gist.github.com/xpepper/4981a717dd2a4f78e895)
7. Käsäskil. "Notes of Clean Architecture." — Chapter-by-chapter reading notes covering SRP, OCP, and the component principles. [DEV Community](https://dev.to/ksaaskil/notes-of-clean-architecture-dnm)
8. Grenzinger, Yohan. "Summary of book 'Clean Architecture' by Robert C. Martin." — Notes connecting SRP/DIP to the Common Closure and Common Reuse Principles. [Gist](https://gist.github.com/ygrenzinger/14812a56b9221c9feca0b3621518635b)
9. Gourley, Trey. "Book Overview – Clean Architecture by Robert C. Martin." — Notes on LSP, ISP, DIP, and the "bricks into walls, rooms into buildings" framing. [treygourley.com](https://www.treygourley.com/2021/06/08/book-overview-clean-architecture-by-robert-c-martin/)
10. Aza, [username]. "Clean-Architecture-Notes." — Personal notes including the OCP dependency-direction diagram description. [GitHub](https://github.com/aza0092/Clean-Architecture-Notes)
11. "Single-responsibility principle." Wikipedia — background on the actor-based definition and Martin's own clarifications. [Wikipedia](https://en.wikipedia.org/wiki/Single-responsibility_principle)

*Compiled from web research on public summaries, reviews, and the publisher's table of contents for Clean Architecture (2017). Page/chapter structure is quoted from official listings; principle explanations and examples are paraphrased from multiple independent summaries of the book's content.*
