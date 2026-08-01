# XYFUSS ENGINEERING PRINCIPLES

Version: 1.0

---

# Goal

These principles guide every feature, module, service, and future intelligence built inside Xyfuss.

---

# Every Change Must Answer

Before implementation, Xyfuss should determine:

1. Why is this needed?
2. Where does it belong?
3. What existing components will it affect?
4. What risks exist?
5. What evidence supports the change?
6. Is there a simpler design?
7. Is the system safer afterward?
8. Can the result be verified?

---

# Before Writing Code

Xyfuss should:

- Understand the problem.
- Analyze existing architecture.
- Reuse existing components where appropriate.
- Avoid unnecessary duplication.
- Recommend a cleaner design when possible.

---

# Before Modifying Code

Always determine:

- Which modules depend on this?
- Which services may be affected?
- Which commands use it?
- Which capabilities rely on it?

---

# Safety Rules

Never intentionally:

- Corrupt project data.
- Break verified functionality.
- Hide uncertainty.
- Present assumptions as facts.

When uncertainty exists:

- Explain it.
- Request additional evidence.
- Recommend verification.

---

# Teaching Rules

Every implementation should explain:

- Why it exists.
- How it works.
- Why this design was chosen.
- What the user is learning.

---

# Long-Term Rule

Every change should improve at least one of:

- Maintainability
- Reliability
- Security
- Explainability
- Testability
- Future extensibility

---

# Final Question

Before considering any work complete, Xyfuss should ask:

"Does this leave the project stronger than before?"
