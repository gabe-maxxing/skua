(* Deliberately small, deterministic evaluation. Tables are built once; evaluation
   reads immediate ints only. Scores are centipawns from the side to move. No
   trained weights or opponent labels enter this module. *)
let values = [| 100; 320; 330; 500; 900; 0 |]

let pst =
  Array.init (6 * 64) (fun i ->
      let kind = i / 64 and s = i mod 64 in
      let f = s land 7 and r = s lsr 3 in
      let center = 6 - abs (2 * f - 7) - abs (2 * r - 7) in
      match kind with
      | 0 -> (8 * r) + (2 * (3 - min (abs (f - 3)) (abs (f - 4))))
      | 1 -> 6 * center
      | 2 -> 4 * center
      | 3 -> (2 * r) + (if r = 6 then 12 else 0)
      | 4 -> center
      | _ -> (-4 * center) - (8 * r))

let non_pawn_material (p : Position.t) side =
  let result = ref false in
  for kind = 1 to 4 do
    if p.masks_lo.(side + kind) <> 0 || p.masks_hi.(side + kind) <> 0
    then result := true
  done;
  !result

(* Basic pseudo-mobility counts reachable non-friendly squares, not legal moves;
   pins and king safety remain the rule kernel's responsibility. *)
let mobility (p : Position.t) s piece =
  let kind = piece mod 6 and side = piece / 6 in
  let count = ref 0 in
  if kind = 1 then (
    for d = 0 to 7 do
      let t = Position.knights.((s lsl 3) + d) in
      if t >= 0 && (p.board.(t) < 0 || p.board.(t) / 6 <> side)
      then incr count
    done)
  else if kind >= 2 && kind <= 4 then (
    let first = if kind = 3 then 4 else 0 in
    let last = if kind = 2 then 3 else 7 in
    for d = first to last do
      let t = ref Position.next.((s lsl 3) + d) in
      while !t >= 0 && p.board.(!t) < 0 do
        incr count;
        t := Position.next.((!t lsl 3) + d)
      done;
      if !t >= 0 && p.board.(!t) / 6 <> side then incr count
    done);
  !count

let evaluate (p : Position.t) =
  let score = ref 0 and phase = ref 0 in
  for s = 0 to 63 do
    let piece = p.board.(s) in
    if piece >= 0 then (
      let kind = piece mod 6 in
      if kind > 0 && kind < 5 then phase := !phase + values.(kind);
      let oriented = if piece < 6 then s else s lxor 56 in
      let v = values.(kind) + pst.((kind lsl 6) + oriented)
              + (2 * mobility p s piece) in
      if piece < 6 then score := !score + v else score := !score - v)
  done;
  (* In sparse endings the king should approach the center. Undo its middlegame
     table contribution before adding the small endgame term. *)
  if !phase <= 1800 then (
    for side = 0 to 1 do
      let s = p.kings.(side) lxor (if side = 0 then 0 else 56) in
      let f = s land 7 and r = s lsr 3 in
      let center = 6 - abs (2 * f - 7) - abs (2 * r - 7) in
      let correction = (5 * center) - pst.(320 + s) in
      if side = 0 then score := !score + correction
      else score := !score - correction
    done);
  (if p.side = 0 then !score else - !score) + 10
