# Engineering rules

- Write the core by hand in OCaml with dune and opam. Avoid filler.
- Keep the playing loop OCaml only. Exclude LLMs, Prolog, bridges and subprocesses.
- Use Stockfish only as an external opponent. Exclude its code, NNUE weights and derived labels.
- Pin external tools exactly. Never vendor them. Ask Gabriel before adding dependencies.
- Link every claim to evidence. PROVEN requires a machine-checked proof.
  CHECKED requires a compiler or tests. MEASURED requires hardware, versions
  and exact commands. Never invent numbers.
- Establish correctness and measure a baseline before optimizing.
- Comment hot paths so Gabriel can explain every step.
- Keep documentation short, technical and in English. Avoid branding and marketing.
- Use review branches. Never push to main. Ask before licensing or publication.
