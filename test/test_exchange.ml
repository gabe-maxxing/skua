open Engine
module P = Position

(* Independent oracle: enumerate all legal moves, then filter recaptures.
   Either side may leave the exchange with gain zero. *)
let rec oracle p m =
  let target = P.dst m in
  let value = [|100;320;330;500;900;0|] in
  let victim = p.P.board.(target) in
  let gain = (if victim < 0 then 100 else value.(victim mod 6))
    + value.(P.promo m) - 100 in
  P.make p m;
  let replies = Array.make P.move_capacity 0 in
  let n = P.generate p replies in
  let best = ref 0 in
  for i = 0 to n - 1 do
    let r = replies.(i) in
    if P.dst r = target && P.is_capture p r then best := max !best (oracle p r)
  done;
  P.unmake p;
  gain - !best

let count = ref 0
let losses = ref 0
let check p =
  let moves = Array.make P.move_capacity 0 in
  let n = P.generate p moves in
  for i = 0 to n - 1 do
    let m = moves.(i) in
    if P.is_capture p m then (
      let before = P.fen p and ply = p.P.ply in
      let expected = oracle p m in
      let actual = Exchange.score p m in
      if expected <> actual || Exchange.losing p m <> (expected < 0) then
        failwith (Printf.sprintf "%s %s expected %d got %d" before (P.uci m) expected actual);
      if P.fen p <> before || p.P.ply <> ply || not (P.hash_ok p) then failwith "exchange mutated root";
      incr count;
      if actual < 0 then incr losses)
  done;
  (moves,n)

let () =
  List.iter (fun fen -> ignore (check (P.of_fen fen))) [
    "7k/8/8/3pP3/8/8/8/K7 w - d6 0 1";
    "1r5k/P7/8/8/8/8/8/7K w - - 0 1";
    "7k/8/8/8/8/1R6/p7/1n5K w - - 0 1";
    "4k3/4n3/8/3p4/3Q4/8/8/4R1K1 w - - 0 1";
    "6k1/8/3r4/3p4/3Q4/8/3R4/6K1 w - - 0 1"];
  let rng = Random.State.make [|261226|] in
  for _ = 1 to 50 do
    let p = P.of_fen P.start in
    for _ = 1 to 60 do
      let moves,n = check p in
      if n > 0 then P.make p moves.(Random.State.int rng n)
    done
  done;
  if !count < 1000 || !losses < 100 then failwith "insufficient coverage";
  Printf.printf "exchange: %d oracle comparisons, %d losses\n" !count !losses

let () =
  (* The boundary is inclusive. Mate windows and positions in check are
     protected separately by the caller. *)
  assert (Search.delta_skip 0 100 300);
  assert (not (Search.delta_skip 0 100 299));
  assert (not (Search.delta_skip 0 900 300));
  assert (not (Search.delta_skip 0 100 (Search.mate - 1)))
