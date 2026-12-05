# Architecture Decision Records

One file per decision: `NNNN-short-title.md`, numbered in order, never renumbered.
Copy `template.md` to start one.

Code comments are not where decisions live (see [ADR-0001](0001-comment-policy.md)).
When a decision is load-bearing for a specific line of code, that line keeps a
one-line pointer: `# WORKAROUND: see ADR-0007` (or `// ...` in TypeScript).
