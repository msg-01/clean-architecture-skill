# Component Principles & Cohesion
### Study Notes — *Clean Architecture* by Robert C. Martin (Chapters 13–14)

> **Who this is for:** you know a *little* about software architecture (maybe you've written some code, built a tool or two) but haven't formally studied component design. No prior knowledge of the book assumed.

---

## 1. Before We Start: What Even Is a "Component"?

Imagine your codebase is a pile of LEGO bricks — each brick is a class. A **component** is a bag you sort some of those bricks into. In real software, a "bag" is something you can build and ship on its own: a JAR file, a DLL, an npm package, a Python wheel, even a microservice.

Once you have more than one bag, two questions come up:

1. **Which bricks go in which bag?** → This is **Cohesion** (Chapter 13)
2. **How should the bags relate to each other?** → This is **Coupling** (Chapter 14)

Martin gives us three principles for each question — six total — plus two simple metrics that let you *measure* whether your components are healthy instead of just guessing.

Here's the map of where we're going:

| # | Principle | Question it answers |
|---|---|---|
| 1 | REP | Should this component be reusable? |
| 2 | CCP | Do these classes change for the same reasons? |
| 3 | CRP | Am I forcing people to depend on stuff they don't need? |
| 4 | ADP | Do my components depend on each other in a circle? |
| 5 | SDP | Am I depending on something less stable than me? |
| 6 | SAP | Is my stable stuff too rigid to extend? |

Let's go one at a time.

---

## 2. Component Cohesion — "What goes in the bag together?"

This is the inward-facing question: given a pile of classes, how do you decide which ones belong in the same deployable unit? Three principles pull in **different directions on purpose** — that tension is the whole point, and we'll come back to it.

### 2.1 REP — Reuse/Release Equivalence Principle

**In one line:** *If you want people to reuse it, you have to release it like a real product.*

You can't ask other teams (or other parts of your own app) to depend on a component that changes randomly with no version number, no changelog, and no warning. If something is meant to be reused, it needs to be:

- Grouped as a cohesive, coherent unit (not a grab-bag of unrelated classes)
- Given version numbers
- Released and documented so consumers know what they're getting and when it changes

**Example:** Think of a shared "date-formatting" utility used across five different apps in your company. If you keep changing its internals without versioning, every app that depends on it breaks unpredictably. REP says: package it, version it, release it — *then* it's genuinely reusable.

### 2.2 CCP — Common Closure Principle

**In one line:** *Group classes that change for the same reasons, at the same time.*

This is the **Single Responsibility Principle**, but scaled up to components. If two classes always get modified together (say, a new business rule always touches both `PricingRule` and `PricingValidator`), keep them in the *same* component. Why? Because if a change only affects one deployable unit, you only need to rebuild, retest, and redeploy *that one thing* — not five different components across the system.

**Example:** In a support-ticket system, if every new "contact reason" requires updating both the ticket classifier and the response template logic, those two probably belong in the same component — not spread across the codebase.

### 2.3 CRP — Common Reuse Principle

**In one line:** *Don't make people depend on things they don't need.*

This is the **Interface Segregation Principle**, scaled up to components. If your component bundles ten unrelated classes together, and a consumer only needs one of them, they still have to depend on (and get redeployed every time you touch) all ten. That's wasteful and fragile.

**Example:** A "Utilities" component that mixes date formatting, image resizing, and email sending is a CRP violation — a consumer that only needs date formatting is now coupled to email-sending changes too, for no reason.

### 2.4 The Tension Diagram

Here's the catch: **REP and CRP push you toward more, smaller components** (easier to reuse cleanly, easier to avoid forcing unwanted dependencies), while **CCP pushes you toward fewer, bigger components** (fewer places a single change has to ripple through).

|  | Pulls toward | Cost if ignored |
|---|---|---|
| **REP** | More components (fine-grained, reusable) | Nobody can trust/reuse your component |
| **CCP** | Fewer components (changes stay local) | Every change ripples across many components |
| **CRP** | More components (no unwanted deps) | Consumers get dragged into changes they don't care about |

Martin draws this as a triangle with REP, CCP, and CRP at the three corners — good component design means finding where *your* system should sit inside that triangle, not maximizing any one corner. Early in a project, teams tend to lean on CCP (keep things simple, changes stay local). As a system matures and gets reused more widely, REP and CRP start to matter more.

**Takeaway:** there's no universally "correct" component boundary — it shifts as your system grows and as reuse needs change.

---

## 3. Component Coupling — "How do the bags relate to each other?"

Now that you know what's *in* each component, the next question is how components should *depend* on one another.

### 3.1 ADP — Acyclic Dependencies Principle

**In one line:** *No cycles in the dependency graph. Ever.*

If Component A depends on B, B depends on C, and C loops back to depend on A — you have a cycle. Martin calls the resulting mess the **"morning after syndrome"**: everyone on the team steps on everyone else's changes, because a change anywhere in that circle ripples through the *entire* circle. You can no longer build, test, or deploy any one component independently.

**How to break a cycle**, once you spot one:

1. **Apply Dependency Inversion** — instead of A depending directly on a concrete class in D, have A depend on an *interface*, and let D implement it. This flips the direction of the dependency.
2. **Extract a new component** — pull the shared functionality that both sides need into a brand-new, lower-level component that both A and D can depend on, breaking the cycle.

**Example:** If your `OrderService` component depends on `InvoiceService`, and `InvoiceService` depends back on something in `OrderService`, you've got a cycle. Extract the shared piece (say, a shared `Money` value type) into its own component that both can depend on downward.

### 3.2 SDP — Stable Dependencies Principle

**In one line:** *Depend in the direction of stability. Never let a stable component depend on a volatile one.*

"Stability" isn't a vibe — Martin gives it a hard number.

- **Ca** (afferent coupling) = how many components depend *on* you (incoming)
- **Ce** (efferent coupling) = how many components *you* depend on (outgoing)

```
Instability (I) = Ce / (Ca + Ce)
```

- **I = 0** → maximally stable. Nothing depends *outward* from you — you have zero outgoing dependencies. Lots of things can safely depend on you, because nobody can force you to change.
- **I = 1** → maximally unstable. You depend on lots of things, and nothing depends on you. You're easy and cheap to change.

**SDP's rule:** as you move *in the direction of a dependency*, instability (I) should decrease. High-level policy and business rules belong in stable components (low I) that other things depend on — not the other way around. If your core business logic depends on a component that changes weekly, every one of those weekly changes threatens to break your core logic.

**Example:** Your `PaymentPolicy` (core business rule, should be very stable) should *not* depend on `ThirdPartyPaymentSDK` (changes whenever the vendor ships an update). Flip it: define an interface in `PaymentPolicy`, and have the SDK-wrapping component implement it.

### 3.3 SAP — Stable Abstractions Principle

**In one line:** *Stable components should also be abstract — so their stability doesn't turn into rigidity.*

Here's the problem SDP creates: if a component is maximally stable (I = 0), nobody can force it to change — great — but that also means *it* can't easily be extended either, since everything depends on its concrete details. That's rigidity, not good design.

Martin's fix: **stable components should be built mostly out of interfaces and abstract classes**, not concrete implementations. That way, the component stays stable (nobody has to change the interface) while still being extensible (new behavior gets added via new classes that implement the interface, without touching existing code — this is just the **Open/Closed Principle** again, one level up).

The matching metric:

```
Abstractness (A) = (# abstract classes + interfaces) / (total # classes in the component)
```

Ranges from 0 (100% concrete) to 1 (100% abstract).

### 3.4 Putting I and A Together: The Main Sequence

Plot every component on a graph — Instability (I) on one axis, Abstractness (A) on the other. The **ideal line** is where `I + A = 1` — Martin calls this the **Main Sequence**. Components that sit near it have a healthy balance. Two danger zones sit at the corners:

| | Concrete (A ≈ 0) | Abstract (A ≈ 1) |
|---|---|---|
| **Stable (I ≈ 0)** | 🚫 **Zone of Pain** — rigid. Everything depends on it, but it has no abstractions to extend through. (Classic example: a database schema, or an over-grown "core" library.) | ✅ Healthy — stable *and* extensible. This is where core interfaces should live. |
| **Unstable (I ≈ 1)** | ✅ Healthy — cheap and safe to change often. This is where volatile business rules, UI, and glue code should live. | 🚫 **Zone of Uselessness** — abstract, but nobody depends on it. Usually "ghost" interfaces nobody ever implemented or that got abandoned. |

To measure exactly how far off the ideal line a component is:

```
Distance (D) = | A + I − 1 |
```

D ranges from 0 (sitting right on the Main Sequence — good) to 1 (as far off as possible — worth investigating). If you ever wire up static-analysis tooling for a codebase, D is the number to watch for components drifting into trouble.

---

## 4. Quick-Reference Cheat Sheet

| Principle | Level | One-line rule | Analogous SOLID principle |
|---|---|---|---|
| **REP** | Cohesion | Reusable = versioned & released | — |
| **CCP** | Cohesion | Group what changes together | SRP |
| **CRP** | Cohesion | Don't force unneeded dependencies | ISP |
| **ADP** | Coupling | No cycles in the dependency graph | — |
| **SDP** | Coupling | Depend toward greater stability | — |
| **SAP** | Coupling | Stable = abstract, unstable = concrete | OCP |

**Metrics to remember:**
- `I = Ce / (Ca + Ce)` — instability (0 = stable, 1 = unstable)
- `A = abstract classes / total classes` — abstractness (0 = concrete, 1 = abstract)
- `D = |A + I − 1|` — distance from the ideal Main Sequence (0 = good, 1 = bad)

---

## 5. Key Takeaways for a First Read

1. Component design isn't about grouping by "topic" or folder-feel — it's about **why things change** and **who depends on whom**.
2. Cohesion (Ch. 13) and Coupling (Ch. 14) are genuinely different problems — solve them in that order: first decide what's *in* a component, then decide how components *relate*.
3. There is no permanently "correct" set of boundaries. Component design is expected to evolve as a project grows — what starts as one component often needs to split later.
4. If you only remember one rule from Chapter 14: **dependencies should point toward stability, and stable things should be abstract.**

---

### Sources / Further Reading
- Martin, Robert C. *Clean Architecture: A Craftsman's Guide to Software Structure and Design* — Part IV: Component Principles (Ch. 13 "Component Cohesion", Ch. 14 "Component Coupling")
- Uncle Bob's *Clean Code* video series, Episode 17: "Component Coupling" (cleancoders.com)
- Community summaries used to cross-check this guide: serodriguez68's Clean Architecture GitHub notes, DevLead.io's "Principles of Component Coupling," and Ismail Bayram's Clean Architecture book notes on Medium.
