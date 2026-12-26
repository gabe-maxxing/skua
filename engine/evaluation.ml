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

(* Phase units sum to 24 for the initial armies. Promotions can exceed
   the initial material, so clamp before interpolating. *)
let units = [|0; 1; 1; 2; 4; 0|]
let flank_advance_mg = 2
let king_center_eg = 5

let blend phase mg eg =
  let phase = min 24 phase in
  ((mg * phase) + (eg * (24 - phase))) / 24

(* Per wing file: intact, advanced once, missing, fully open.
   The same oriented squares serve both colours. *)
let shield_values = [| 10; 4; -9; -18 |]

let shield (p : Position.t) side =
  let flip = if side = 0 then 0 else 56 in
  let king = p.kings.(side / 6) lxor flip in
  let file = king land 7 in
  if king >= 16 || (file >= 3 && file <= 4) then 0
  else (
    let first = if file <= 2 then 0 else 5 in
    let result = ref 0 in
    for f = first to first + 2 do
      let front = (king land 56) + 8 + f in
      let index =
        if p.board.(front lxor flip) = side then 0
        else if p.board.((front + 8) lxor flip) = side then 1
        else (
          let sq = ref (8 + f) in
          while !sq < 56 && p.board.(!sq) <> side && p.board.(!sq) <> 6 - side do
            sq := !sq + 8
          done;
          if !sq >= 56 then 3 else 2)
      in
      result := !result + shield_values.(index)
    done;
    !result)

let evaluate (p : Position.t) =
  let common = ref 0 and phase = ref 0 and mg = ref 0 and eg = ref 0 in
  for s = 0 to 63 do
    let piece = p.board.(s) in
    if piece >= 0 then (
      let kind = piece mod 6 in
      let sign = if piece < 6 then 1 else -1 in
      phase := !phase + units.(kind);
      let oriented = if piece < 6 then s else s lxor 56 in
      let square = pst.((kind lsl 6) + oriented) in
      common := !common + sign * (values.(kind) + (2 * mobility p s piece));
      if kind = 0 then (
        (* Preserve central expansion while discouraging early flank pushes. *)
        let file = oriented land 7 in
        let advance = if file < 2 || file > 5 then flank_advance_mg else 8 in
        mg := !mg + sign * (square + (advance - 8) * (oriented lsr 3));
        eg := !eg + sign * square)
      else if kind = 5 then (
        let f = oriented land 7 and r = oriented lsr 3 in
        let center = 6 - abs (2 * f - 7) - abs (2 * r - 7) in
        mg := !mg + sign * square;
        eg := !eg + sign * king_center_eg * center)
      else common := !common + sign * square)
  done;
  let score = !common + blend !phase (!mg + shield p 0 - shield p 6) !eg in
  (if p.side = 0 then score else -score) + 10
