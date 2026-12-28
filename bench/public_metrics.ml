(* Fixed public allocation workload. No engine changes and no match results.
   Parsing, TT/buffer creation, warmup, GC and printing are outside measurement.
   Search.run includes reset/iteration/root checks; no protocol or clock callback. *)
open Engine
module P = Position
module S = Search
module T = Transposition

let ignore_iteration (_ : S.t) = ()
let nodes = 20000
let config : S.config = { nmp = true; lmr = true; futility = true }
let ensure b text = if not b then failwith text

let measure id fen =
  let pos = P.of_fen fen in
  let original = Marshal.to_string pos [Marshal.No_sharing] in
  let s = S.create pos (T.create 16) config (Atomic.make false) in
  S.run s ~depth:124 ~nodes ~on_iteration:ignore_iteration;
  ensure (Marshal.to_string pos [Marshal.No_sharing] = original) "warmup changed position";
  T.clear s.S.tt;
  Gc.full_major ();
  let before_empty = Gc.allocated_bytes () in
  let after_empty = Gc.allocated_bytes () in
  let overhead = after_empty -. before_empty in
  let before = Gc.allocated_bytes () in
  S.run s ~depth:124 ~nodes ~on_iteration:ignore_iteration;
  let after = Gc.allocated_bytes () in
  let raw = after -. before in
  let corrected = raw -. overhead in
  ensure (corrected >= 0.) "allocation calibration exceeds measured bytes";
  let words = corrected /. float_of_int (Sys.word_size / 8) in
  ensure (s.S.nodes > 0 && s.S.nodes <= nodes) "invalid measured node count";
  ensure (Marshal.to_string pos [Marshal.No_sharing] = original) "measurement changed position";
  Printf.printf "%s,%s,%d,%.17g,%.17g,%.17g,%.17g,%s,%d,%d\n%!"
    id fen s.S.nodes words (words /. float_of_int s.S.nodes) raw overhead
    (P.uci s.S.best_move) s.S.best_score s.S.completed_depth

let () =
  ensure (Sys.word_size = 64) "64-bit runtime required";
  if Array.length Sys.argv <> 2 then failwith "usage: public_metrics.exe heap-fens.tsv";
  let channel = open_in Sys.argv.(1) in
  let rows = ref [] in
  (try while true do rows := input_line channel :: !rows done with End_of_file -> close_in channel);
  let rows = List.rev !rows in
  ensure (List.length rows = 50) "require exactly 50 frozen positions";
  print_endline "id,fen,nodes,allocated_words,words_per_node,raw_allocated_bytes,measurement_overhead_bytes,bestmove,score,completed_depth";
  List.iter (fun row ->
      match String.split_on_char '\t' row with
      | [id; fen] -> measure id fen
      | _ -> failwith "malformed input row") rows
