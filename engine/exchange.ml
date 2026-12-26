(* Static exchanges on one square. Both sides can decline a recapture.
   Scan backwards from the target after every capture to expose x-rays.
   Legal king moves and pins are checked by the existing mutable kernel. *)
module P = Position

let value piece = Evaluation.values.(piece mod 6)
let promotion k = value k - value 0

(* Stop when a reply reaches [threshold]. A lower result is exact.
   Reply gains are nonnegative, so a capture worth at most [best] cannot
   improve it. Each recursion removes a piece. No move lists or heap nodes. *)
let rec replies (p : P.t) target threshold =
  let victim = p.board.(target) in
  if victim mod 6 = 5 then 0
  else (
    let best = ref 0 in
    let side = p.side in
    let row = (target lsr 3) + (if side = 0 then -1 else 1) in
    if row >= 0 && row < 8 then (
      let file = target land 7 in
      for offset = 0 to 1 do
        let f = file + (2 * offset) - 1 in
        let src = (row lsl 3) + f in
        if f >= 0 && f < 8 && p.board.(src) = side then (
          let promotes = target < 8 || target >= 56 in
          for kind = (if promotes then 1 else 0) to (if promotes then 4 else 0) do
            if !best < threshold then
              best := consider p target src kind !best
          done)
      done);
    let direction = ref 0 in
    while !direction < 8 && !best < min threshold (value victim) do
      let i = (target lsl 3) + !direction in
      let knight = P.knights.(i) in
      if knight >= 0 && p.board.(knight) = side + 1 then
        best := consider p target knight 0 !best;
      let first = P.next.(i) in
      let src = ref first in
      while !src >= 0 && p.board.(!src) < 0 do
        src := P.next.((!src lsl 3) + !direction)
      done;
      if !src >= 0 then (
        let kind = p.board.(!src) - side in
        if kind = 4 || kind = (if !direction < 4 then 2 else 3)
           || (kind = 5 && !src = first) then
          best := consider p target !src 0 !best);
      incr direction
    done;
    !best)

and consider (p : P.t) target src kind best =
  let gain = value p.board.(target) + promotion kind in
  if gain <= best then best
  else (
    let side = p.side in
    P.make p (P.encode src target kind);
    let result =
      if P.checked p side then best
      else max best (gain - replies p target (gain - best))
    in
    P.unmake p;
    result)

let gain (p : P.t) m =
  let victim = p.board.(P.dst m) in
  (if victim < 0 then value 0 else value victim) + promotion (P.promo m)

let score p m =
  let initial = gain p m in
  P.make p m;
  let response = replies p (P.dst m) max_int in
  P.unmake p;
  initial - response

let losing p m =
  let initial = gain p m in
  P.make p m;
  let loss = replies p (P.dst m) (initial + 1) > initial in
  P.unmake p;
  loss
