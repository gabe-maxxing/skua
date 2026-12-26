(* One deterministic search worker. All recursive-node storage is preallocated.
   Control-plane timing, UCI strings and iteration reports are outside the node
   kernel. Atomic cancellation and a strict node budget require no boxing. *)
let max_ply = 128
let infinity = 32000
let mate = Transposition.mate

type config = { mutable nmp : bool; mutable lmr : bool; mutable futility : bool }
let default_config () = { nmp = false; lmr = false; futility = false }

type t = {
  pos : Position.t;
  tt : Transposition.t;
  config : config;
  stop : bool Atomic.t;
  moves : int array array;
  orders : int array array;
  pv : int array array;
  pv_length : int array;
  killer1 : int array;
  killer2 : int array;
  history : int array;
  mutable nodes : int;
  mutable qnodes : int;
  mutable seldepth : int;
  mutable max_nodes : int;
  mutable tt_hits : int;
  mutable nmp_cuts : int;
  mutable lmr_searches : int;
  mutable futility_skips : int;
  mutable horizon_limits : int;
  mutable completed_depth : int;
  mutable best_move : int;
  mutable best_score : int;
  mutable aborted : bool;
  best_pv : int array;
  mutable best_pv_length : int;
}

let create pos tt config stop =
  { pos; tt; config; stop;
    moves = Array.init max_ply (fun _ -> Array.make Position.move_capacity 0);
    orders = Array.init max_ply (fun _ -> Array.make Position.move_capacity 0);
    pv = Array.init max_ply (fun _ -> Array.make max_ply 0);
    pv_length = Array.make max_ply 0;
    killer1 = Array.make max_ply 0; killer2 = Array.make max_ply 0;
    history = Array.make (12 * 64) 0;
    nodes = 0; qnodes = 0; seldepth = 0; max_nodes = max_int;
    tt_hits = 0; nmp_cuts = 0; lmr_searches = 0; futility_skips = 0;
    horizon_limits = 0; completed_depth = 0; best_move = 0; best_score = 0;
    aborted = false; best_pv = Array.make max_ply 0; best_pv_length = 0 }

exception Stopped

let tick s ply quiescent =
  if Atomic.get s.stop || s.nodes >= s.max_nodes then raise_notrace Stopped;
  s.nodes <- s.nodes + 1;
  if quiescent then s.qnodes <- s.qnodes + 1;
  if ply > s.seldepth then s.seldepth <- ply

let draw (p : Position.t) =
  Position.insufficient p
  || (p.null_floor = 0 && (p.half >= 100 || Position.is_repetition p))

let order s ply count tt_move =
  for i = 0 to count - 1 do
    let m = s.moves.(ply).(i) in
    let piece = s.pos.board.(Position.src m) in
    let captured = s.pos.board.(Position.dst m) in
    let capture = Position.is_capture s.pos m in
    let promotion = Position.promo m in
    let value =
      if m = tt_move then 2000000
      else if capture || promotion <> 0 then
        let victim = if captured < 0 then 100
          else Evaluation.values.(captured mod 6) in
        1000000 + (16 * victim) - Evaluation.values.(piece mod 6)
        + (if promotion = 0 then 0 else Evaluation.values.(promotion))
      else if m = s.killer1.(ply) then 900000
      else if m = s.killer2.(ply) then 800000
      else s.history.((piece lsl 6) + Position.dst m)
    in
    s.orders.(ply).(i) <- value
  done

let pick s ply first count =
  let best = ref first in
  for j = first + 1 to count - 1 do
    if s.orders.(ply).(j) > s.orders.(ply).(!best)
    then best := j
  done;
  let m = s.moves.(ply).(!best) and score = s.orders.(ply).(!best) in
  s.moves.(ply).(!best) <- s.moves.(ply).(first);
  s.orders.(ply).(!best) <- s.orders.(ply).(first);
  s.moves.(ply).(first) <- m;
  s.orders.(ply).(first) <- score;
  m

let update_pv s ply m =
  s.pv.(ply).(ply) <- m;
  let length = s.pv_length.(ply + 1) in
  for i = ply + 1 to length - 1 do s.pv.(ply).(i) <- s.pv.(ply + 1).(i) done;
  s.pv_length.(ply) <- max (ply + 1) length

let quiet_cut s ply depth m piece =
  if s.killer1.(ply) <> m then (
    s.killer2.(ply) <- s.killer1.(ply);
    s.killer1.(ply) <- m);
  let i = (piece lsl 6) + Position.dst m in
  s.history.(i) <- min 100000 (s.history.(i) + (depth * depth))

(* Selection swaps can reverse equal priorities when earlier quiet moves
   are removed. A tie requires the original layout for exact node parity. *)
let tied scores count =
  let found = ref false in
  for i = 1 to count - 1 do
    for j = 0 to i - 1 do
      if scores.(i) = scores.(j) then found := true
    done
  done;
  !found

(* Quiescence includes all evasions while in check, promotions, safe captures and
   quiet checking moves for the first two q-plies. The latter bound prevents
   checking explosions; max_ply is an explicit heuristic horizon, never proof. *)
let rec quiescence s alpha beta ply qply =
  tick s ply true;
  s.pv_length.(ply) <- ply;
  let checked = Position.checked s.pos s.pos.side in
  (* Once quiet checks expire, only tactical moves enter recursion.
     An empty tactical list still needs a legal-move witness for stalemate. *)
  let limited = not checked && qply >= 2 in
  let count =
    if limited then Position.generate_tactical s.pos s.moves.(ply)
    else Position.generate s.pos s.moves.(ply)
  in
  if count = 0 && (not limited || Position.generate s.pos s.moves.(ply) = 0) then (if checked then -mate + ply else 0)
  else if draw s.pos then 0
  else if ply >= max_ply - 2 then (
    s.horizon_limits <- s.horizon_limits + 1;
    Evaluation.evaluate s.pos)
  else (
    let stand = Evaluation.evaluate s.pos in
    if not checked && stand >= beta then stand
    else (
      let a = ref (if checked then alpha else max alpha stand) in
      let best = ref (if checked then -infinity else stand) in
      let i = ref 0 in
      order s ply count 0;
      let count =
        if limited && tied s.orders.(ply) count then (
          let full = Position.generate s.pos s.moves.(ply) in
          order s ply full 0;
          full)
        else count
      in
      while !i < count && !a < beta do
        let m = pick s ply !i count in
        let capture = Position.is_capture s.pos m in
        let promote = Position.promo m <> 0 in
        if checked || capture || promote || qply < 2 then (
          let gain = if capture then Exchange.gain s.pos m else 0 in
          Position.make s.pos m;
          (* Keep evasions, promotions and checking captures. A quiet check
             remains eligible only inside the two-ply window above. *)
          let explore = checked || promote || Position.checked s.pos s.pos.side
            || (capture && Exchange.replies s.pos (Position.dst m) (gain + 1) <= gain) in
          if explore then (
            let score = -quiescence s (-beta) (- !a) (ply + 1) (qply + 1) in
            Position.unmake s.pos;
            if score > !best then best := score;
            if score > !a then (a := score; update_pv s ply m))
          else Position.unmake s.pos);
        incr i
      done;
      !best))

let rec negamax s depth alpha beta ply allow_null pv_node =
  if depth <= 0 then quiescence s alpha beta ply 0
  else (
    tick s ply false;
    s.pv_length.(ply) <- ply;
    let checked = Position.checked s.pos s.pos.side in
    let count = Position.generate s.pos s.moves.(ply) in
    if count = 0 then (if checked then -mate + ply else 0)
    else if draw s.pos then 0
    else if ply >= max_ply - 2 then (
      s.horizon_limits <- s.horizon_limits + 1;
      Evaluation.evaluate s.pos)
    else (
      let slot = Transposition.index s.tt s.pos in
      let hit = Transposition.matches s.tt s.pos slot in
      let tt_move = if hit then s.tt.move.(slot) else 0 in
      let tt_score = if hit then Transposition.from_table s.tt.score.(slot) ply else 0 in
      (* Board hashes omit reversible history and the fifty-move counter. Use
         scores only immediately after an irreversible move and outside null
         subtrees; matching moves can still order legal moves everywhere. *)
      let tt_cut = hit && not pv_node && Transposition.score_context s.pos
        && s.tt.context.(slot) = 1 && s.tt.depth.(slot) >= depth
        && (s.tt.bound.(slot) = Transposition.exact
            || (s.tt.bound.(slot) = Transposition.lower && tt_score >= beta)
            || (s.tt.bound.(slot) = Transposition.upper && tt_score <= alpha)) in
      if tt_cut then (s.tt_hits <- s.tt_hits + 1; tt_score)
      else (
        let static = Evaluation.evaluate s.pos in
        let null_cut = ref false and null_score = ref 0 in
        if s.config.nmp && allow_null && not pv_node && not checked
           && depth >= 3 && s.pos.half < 90
           && abs beta < Transposition.mate_threshold
           && static >= beta && Evaluation.non_pawn_material s.pos s.pos.side then (
          Position.make_null s.pos;
          null_score := -negamax s (depth - 3) (-beta) (1 - beta) (ply + 1) false false;
          Position.unmake s.pos;
          if !null_score >= beta then (
            null_cut := true;
            s.nmp_cuts <- s.nmp_cuts + 1));
        if !null_cut then !null_score
        else (
          order s ply count tt_move;
          let a = ref alpha and best = ref (-infinity) and best_move = ref 0 in
          let i = ref 0 and searched = ref 0 in
          while !i < count && !a < beta do
            let m = pick s ply !i count in
            let piece = s.pos.board.(Position.src m) in
            let quiet = not (Position.is_capture s.pos m) && Position.promo m = 0 in
            Position.make s.pos m;
            let gives_check = Position.checked s.pos s.pos.side in
            (* Heuristic cuts are opt-in. Never prune the first legal move, a
               check evasion, capture, promotion, or checking move. *)
            let skip = s.config.futility && not pv_node && not checked
              && quiet && not gives_check && !searched > 0 && depth <= 2
              && abs !a < Transposition.mate_threshold
              && static + (150 * depth) <= !a in
            if skip then (
              s.futility_skips <- s.futility_skips + 1;
              Position.unmake s.pos)
            else (
              let score = ref 0 in
              if !searched = 0 then
                score := -negamax s (depth - 1) (-beta) (- !a) (ply + 1) true pv_node
              else (
                let reduce = s.config.lmr && depth >= 3 && !searched >= 4
                  && quiet && not checked && not gives_check && not pv_node in
                if reduce then (
                  s.lmr_searches <- s.lmr_searches + 1;
                  score := -negamax s (depth - 2) (- !a - 1) (- !a) (ply + 1) true false)
                else score := !a + 1;
                if !score > !a then
                  score := -negamax s (depth - 1) (- !a - 1) (- !a) (ply + 1) true false;
                if !score > !a && !score < beta then
                  score := -negamax s (depth - 1) (-beta) (- !a) (ply + 1) true pv_node);
              Position.unmake s.pos;
              incr searched;
              if !score > !best then (best := !score; best_move := m);
              if !score > !a then (a := !score; update_pv s ply m);
              if !a >= beta && quiet then quiet_cut s ply depth m piece);
            incr i
          done;
          let bound = if !best <= alpha then Transposition.upper
            else if !best >= beta then Transposition.lower else Transposition.exact in
          Transposition.store s.tt s.pos depth !best bound !best_move ply;
          !best))))

let reset s max_nodes =
  s.nodes <- 0; s.qnodes <- 0; s.seldepth <- 0;
  s.max_nodes <- if max_nodes <= 0 then max_int else max_nodes;
  s.tt_hits <- 0; s.nmp_cuts <- 0; s.lmr_searches <- 0;
  s.futility_skips <- 0; s.horizon_limits <- 0;
  s.completed_depth <- 0; s.best_move <- 0; s.best_score <- 0;
  s.best_pv_length <- 0; s.aborted <- false;
  Array.fill s.history 0 (Array.length s.history) 0;
  Array.fill s.killer1 0 max_ply 0;
  Array.fill s.killer2 0 max_ply 0;
  Array.fill s.pv_length 0 max_ply 0;
  s.tt.generation <- s.tt.generation + 1

let run s ~depth ~nodes ~on_iteration =
  reset s nodes;
  let root_ply = s.pos.ply in
  let count = Position.generate s.pos s.moves.(0) in
  if count > 0 then (
    s.best_move <- s.moves.(0).(0);
    s.best_pv.(0) <- s.best_move;
    s.best_pv_length <- 1);
  s.best_score <- if count = 0 then
      (if Position.checked s.pos s.pos.side then -mate else 0)
    else Evaluation.evaluate s.pos;
  if count = 0 || draw s.pos then (
    s.best_score <- if count > 0 then 0 else s.best_score;
    on_iteration s)
  else (
    let limit = min (max_ply - 4) (max 1 depth) in
    (try
       for d = 1 to limit do
         let score = negamax s d (-infinity) infinity 0 true true in
         s.completed_depth <- d;
         s.best_score <- score;
         if s.pv_length.(0) > 0 then (
           s.best_move <- s.pv.(0).(0);
           s.best_pv_length <- s.pv_length.(0);
           Array.blit s.pv.(0) 0 s.best_pv 0 s.best_pv_length);
         on_iteration s
       done
     with Stopped -> s.aborted <- true);
    (* Cancellation can unwind any recursive frame. Restore all outstanding
       real/null moves before returning to the protocol thread. *)
    while s.pos.ply > root_ply do Position.unmake s.pos done);
  if s.pos.ply <> root_ply || not (Position.hash_ok s.pos)
  then failwith "search failed to restore root position"
