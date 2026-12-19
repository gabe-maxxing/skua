# CHECKED · Kaoly client smoke test

External checkout at [7bfd9c8](https://github.com/gabe-maxxing/kaoly/tree/7bfd9c83070eb46a82b192a8b9a52b21aa0de6c5).
OCaml 5.3.0 and Python 3.12.14. Reproduce in a disposable checkout.
The local launcher invokes the entry point declared by setup.cfg.

```sh
printf '%s\n' '#!/usr/bin/env python' 'from kaoly_bridge import main' 'raise SystemExit(main())' > kao-bridge
chmod +x kao-bridge
echo 'let () = print_endline (Kaoly.request "examples/exports.json" {|{"v":1,"op":"call","task":"stats.average","args":[10,20,30]}|})' > run.ml
ocamlopt -I +unix -I clients unix.cmxa clients/kaoly.ml run.ml -o run
PATH="$PWD:$PATH" PYTHONPATH="$PWD" ./run
```

Observed stdout

```json
{"v": 1, "result": 20}
```
