(* Build a reproducible, disjoint opening pool with the baseline engine only. *)
open Engine
module P = Position

let moves = Array.make P.move_capacity 0
let replies = Array.make P.move_capacity 0
let table = Transposition.create 16
let config : Search.config = { nmp = true; lmr = true; futility = true }
let seen = Hashtbl.create 4096

let mate_in_one p n =
  let rec check i =
    if i = n then false
    else (
      P.make p moves.(i);
      let mate = P.checked p p.side && P.generate p replies = 0 in
      P.unmake p;
      mate || check (i + 1))
  in
  check 0

let candidate rng plies =
  let p = P.of_fen P.start in
  let rec play n acc =
    if n = 0 then Some (List.rev acc)
    else
      let count = P.generate p moves in
      if count = 0 then None
      else (
        let m = moves.(Random.State.int rng count) in
        P.make p m;
        if P.is_repetition p then None else play (n - 1) (P.uci m :: acc))
  in
  match play plies [] with
  | None -> None
  | Some line ->
      (* History keys ignore en passant if no legal capture exists. *)
      let key = (p.history_lo.(p.ply), p.history_hi.(p.ply)) in
      let n = P.generate p moves in
      if n = 0 || P.checked p p.side || Hashtbl.mem seen key || mate_in_one p n
      then None
      else (
        let fen = P.fen p in
        Transposition.clear table;
        let s = Search.create (P.of_fen fen) table config (Atomic.make false) in
        Search.run s ~depth:124 ~nodes:20000 ~on_iteration:ignore;
        if s.completed_depth = 0 || abs s.best_score > 100 then None
        else (
          Hashtbl.add seen key ();
          Some (fen, s.best_score, String.concat " " line)))

let generate split seed count =
  let rng = Random.State.make [| seed |] in
  let rec loop id attempts =
    if attempts > 100 * count then failwith "insufficient unique positions"
    else if id <= count then
      let plies = 8 + (id mod 2) + (2 * Random.State.int rng 4) in
      match candidate rng plies with
      | None -> loop id (attempts + 1)
      | Some (fen, score, line) ->
          Printf.printf "%s\t%d\t%s%05d\t%s\t%d\t%s\n%!" split seed split id fen score line;
          loop (id + 1) (attempts + 1)
  in
  loop 1 0

let () =
  let count = int_of_string Sys.argv.(1) in
  if count < 2 then invalid_arg "need both sides to move";
  print_endline "split\tseed\tid\tfen\tcp\tprefix";
  generate "train" 20261226 400;
  generate "judge" 20261227 count
