open Engine
module P = Position
let all = Array.make P.move_capacity 0
let tactical = Array.copy all
let check p =
  let n = P.generate p all in
  let k = P.generate_tactical p tactical in
  let j = ref 0 in
  for i = 0 to n - 1 do
    let m = all.(i) in
    if P.is_capture p m || P.promo m <> 0 then (
      if !j >= k || tactical.(!j) <> m then failwith (P.fen p);
      incr j)
  done;
  if !j <> k then failwith "extra tactical moves";
  n
let () =
  let rng = Random.State.make [| 20261226 |] in
  List.iter (fun fen -> ignore (check (P.of_fen fen))) [
    "7k/8/8/3pP3/8/8/8/K7 w - d6 0 1";
    "1r5k/P7/8/8/8/8/8/7K w - - 0 1";
    "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1" ];
  for _ = 1 to 50 do
    let p = P.of_fen P.start in
    for _ = 1 to 60 do
      let n = check p in
      if n > 0 then P.make p all.(Random.State.int rng n)
    done
  done;
  let p = P.of_fen "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1" in
  let s = Search.create p (Transposition.create 1) (Search.default_config ()) (Atomic.make false) in
  Search.reset s 20000;
  if Search.quiescence s (-30000) 30000 2 2 <> 0 then failwith "stalemate"
