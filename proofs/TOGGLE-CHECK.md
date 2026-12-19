# A finite test for the square-update contract

[Open theorem](CONTRACTS.md) · [Claims ledger](../docs/CLAIMS.md)

**CHECKED** — OCaml 5.3.0 on Linux x86-64, both [Phase 0 layouts](../engine/bitboard.ml).
For each layout, use the empty and full masks, every singleton and every
singleton complement. For each of those 130 masks, toggle each of 64 squares
and inspect all 64 results. Setup checks are excluded from the count.

## Replay from the repository root

```sh
set -eu
d=_build/toggle-check
mkdir -p "$d"
cat > "$d/check_toggle.ml" <<'ML'
(* Finite checks only. Link against the actual engine/bitboard.ml. *)
module Check (B : Bitboard.S) = struct
  (* Each starting board is specified by a predicate on square numbers.
     The expected result uses Boolean inequality instead of shifts or masks. *)
  let one_board initially =
    let board = ref B.empty in
    for s = 0 to 63 do
      if initially s then board := B.toggle !board s
    done;
    let original = !board in
    for j = 0 to 63 do
      if B.has original j <> initially j then failwith "setup mismatch"
    done;
    let comparisons = ref 0 in
    for i = 0 to 63 do
      let moved = B.toggle original i in
      for j = 0 to 63 do
        let expected = initially j <> (i = j) in
        if B.has moved j <> expected then
          failwith (Printf.sprintf "toggle mismatch at i=%d j=%d" i j);
        incr comparisons
      done
    done;
    !comparisons

  let run layout =
    let total = ref 0 in
    let check predicate = total := !total + one_board predicate in
    check (fun _ -> false);
    check (fun _ -> true);
    for s = 0 to 63 do
      check (fun j -> s = j);
      check (fun j -> s <> j)
    done;
    Printf.printf "CHECKED %s: %d post-toggle observations\n" layout !total
end

module Boxed = Check (Bitboard.Boxed)
module Split = Check (Bitboard.Split)

(* A deliberately broken operation. On the empty board it passes the
   double-toggle test but fails the single-square contract. *)
let negative_control () =
  let open Bitboard.Boxed in
  let noop board _ = board in
  let i = 63 in
  let unchanged = noop (noop empty i) i in
  for j = 0 to 63 do
    if has unchanged j <> has empty j then failwith "invalid control"
  done;
  if has (noop empty i) i = (not (has empty i)) then
    failwith "control missed the fault";
  print_endline "CHECKED no-op at h8: round trip passes, square contract fails"

let () =
  Boxed.run "boxed";
  Split.run "split";
  negative_control ()
ML
ocamlopt -c -o "$d/bitboard.cmx" engine/bitboard.ml
ocamlopt -I "$d" "$d/bitboard.cmx" "$d/check_toggle.ml" -o "$d/check_toggle"
"$d/check_toggle"
```

## Expected output

```text
CHECKED boxed: 532480 post-toggle observations
CHECKED split: 532480 post-toggle observations
CHECKED no-op at h8: round trip passes, square contract fails
```

The deliberately broken operation leaves h8 unchanged. The stronger check
rejects it. This exercise covers a sample of masks and observes the public
interface. A full representation proof would also inspect the physical bits.
