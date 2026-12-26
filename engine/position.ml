(* Mutable rule kernel. All move-loop state is immediate integers in fixed arrays.
   The Phase-0 Chess.Make implementations remain independent reference controls.
   Piece masks and the 64-bit Zobrist key use two 32-bit native-int halves: OCaml
   Int64 operations would otherwise allocate boxes in the hot loop. *)
let start = Chess.start
let pieces = Chess.pieces
let capacity = 4096
let undo_width = 16
let move_capacity = 512
let src m = m land 63
let dst m = (m lsr 6) land 63
let promo m = (m lsr 12) land 7
let encode s d p = s lor (d lsl 6) lor (p lsl 12)

type t = {
  board : int array;
  masks_lo : int array;
  masks_hi : int array;
  kings : int array;
  mutable side : int;
  mutable castle : int;
  mutable ep : int;
  mutable half : int;
  mutable full : int;
  mutable key_lo : int;
  mutable key_hi : int;
  mutable ply : int;
  mutable null_floor : int;
  undo : int array;
  history_lo : int array;
  history_hi : int array;
}

let direction_f = [| -1; 1; -1; 1; 0; -1; 1; 0 |]
let direction_r = [| -1; -1; 1; 1; -1; 0; 0; 1 |]
let knight_f = [| -1; 1; -2; 2; -2; 2; -1; 1 |]
let knight_r = [| -2; -2; -1; -1; 1; 1; 2; 2 |]
let neighbors df dr =
  Array.init (64 * 8) (fun i ->
      let s = i / 8 and d = i mod 8 in
      let f = (s land 7) + df.(d) and r = (s lsr 3) + dr.(d) in
      if f < 0 || f > 7 || r < 0 || r > 7 then -1 else (r lsl 3) + f)
let next = neighbors direction_f direction_r
let knights = neighbors knight_f knight_r

(* SplitMix64 is only a deterministic table initializer, not a security primitive.
   Seed and key indexing are fixed for reproducibility. No randomness in search. *)
let zobrist_seed = "0x534b55415f563130"
let zlo, zhi =
  let state = ref 0x534b55415f563130L in
  let lo = Array.make 850 0 and hi = Array.make 850 0 in
  for i = 0 to 849 do
    state := Int64.add !state 0x9e3779b97f4a7c15L;
    let x = ref !state in
    x := Int64.mul (Int64.logxor !x (Int64.shift_right_logical !x 30))
        0xbf58476d1ce4e5b9L;
    x := Int64.mul (Int64.logxor !x (Int64.shift_right_logical !x 27))
        0x94d049bb133111ebL;
    x := Int64.logxor !x (Int64.shift_right_logical !x 31);
    lo.(i) <- Int64.to_int (Int64.logand !x 0xffffffffL);
    hi.(i) <- Int64.to_int (Int64.shift_right_logical !x 32)
  done;
  (lo, hi)

let xor_key p i =
  p.key_lo <- p.key_lo lxor zlo.(i);
  p.key_hi <- p.key_hi lxor zhi.(i)

let toggle_piece p piece s =
  if s < 32 then p.masks_lo.(piece) <- p.masks_lo.(piece) lxor (1 lsl s)
  else p.masks_hi.(piece) <- p.masks_hi.(piece) lxor (1 lsl (s - 32));
  xor_key p ((piece lsl 6) + s)

let remove p s =
  let piece = p.board.(s) in
  p.board.(s) <- -1;
  toggle_piece p piece s

let add p piece s =
  p.board.(s) <- piece;
  toggle_piece p piece s;
  if piece mod 6 = 5 then p.kings.(piece / 6) <- s

let attacked p color s =
  let result = ref false in
  let pawn_rank = (s lsr 3) + (if color = 0 then -1 else 1) in
  let f = s land 7 in
  if pawn_rank >= 0 && pawn_rank < 8 then (
    if f > 0 && p.board.((pawn_rank lsl 3) + f - 1) = color then result := true;
    if f < 7 && p.board.((pawn_rank lsl 3) + f + 1) = color then result := true);
  let d = ref 0 in
  while not !result && !d < 8 do
    let n = knights.((s lsl 3) + !d) in
    if n >= 0 && p.board.(n) = color + 1 then result := true;
    let n = next.((s lsl 3) + !d) in
    if n >= 0 && p.board.(n) = color + 5 then result := true;
    incr d
  done;
  d := 0;
  while not !result && !d < 8 do
    let square = ref next.((s lsl 3) + !d) in
    while !square >= 0 && p.board.(!square) = -1 do
      square := next.((!square lsl 3) + !d)
    done;
    if !square >= 0 then (
      let piece = p.board.(!square) in
      if piece = color + 4 || piece = color + (if !d < 4 then 2 else 3)
      then result := true);
    incr d
  done;
  !result

let checked p color = attacked p (6 - color) p.kings.(color / 6)

(* FIDE repetition ignores an EP target when no legal EP capture exists. Inspect
   the two possible pawn captures directly; restore the mailbox before returning.
   Attack tests read only the mailbox and king locations during this local probe. *)
let legal_ep p =
  if p.ep < 0 then false
  else
    let from_rank = (p.ep lsr 3) + (if p.side = 0 then -1 else 1) in
    let target_file = p.ep land 7 in
    let victim = p.ep + (if p.side = 0 then -8 else 8) in
    let result = ref false in
    for direction = -1 to 1 do
      if direction <> 0 then (
        let f = target_file + direction in
        if f >= 0 && f < 8 then (
          let s = (from_rank lsl 3) + f in
          if p.board.(s) = p.side then (
            let captured = p.board.(victim) in
            p.board.(s) <- -1;
            p.board.(victim) <- -1;
            p.board.(p.ep) <- p.side;
            if not (checked p p.side) then result := true;
            p.board.(p.ep) <- -1;
            p.board.(victim) <- captured;
            p.board.(s) <- p.side)))
    done;
    !result

let record_history p =
  let irrelevant_ep = p.ep >= 0 && not (legal_ep p) in
  if irrelevant_ep then (
    p.history_lo.(p.ply) <- p.key_lo lxor zlo.(786 + p.ep) lxor zlo.(785);
    p.history_hi.(p.ply) <- p.key_hi lxor zhi.(786 + p.ep) lxor zhi.(785))
  else (
    p.history_lo.(p.ply) <- p.key_lo;
    p.history_hi.(p.ply) <- p.key_hi)

let recompute_lo p =
  let result = ref (zlo.(769 + p.castle) lxor zlo.(786 + p.ep)) in
  if p.side = 6 then result := !result lxor zlo.(768);
  for s = 0 to 63 do
    if p.board.(s) >= 0 then result := !result lxor zlo.((p.board.(s) lsl 6) + s)
  done;
  !result

let recompute_hi p =
  let result = ref (zhi.(769 + p.castle) lxor zhi.(786 + p.ep)) in
  if p.side = 6 then result := !result lxor zhi.(768);
  for s = 0 to 63 do
    if p.board.(s) >= 0 then result := !result lxor zhi.((p.board.(s) lsl 6) + s)
  done;
  !result

let hash_ok p = p.key_lo = recompute_lo p && p.key_hi = recompute_hi p

let of_fen text =
  if Sys.int_size <> 63 then invalid_arg "Skua requires 64-bit OCaml";
  let reference = Chess.Default.of_fen text in
  let p = {
    board = Array.init 64 (Chess.Default.at reference);
    masks_lo = Array.make 12 0; masks_hi = Array.make 12 0;
    kings = Array.make 2 (-1);
    side = reference.Chess.Default.side; castle = reference.Chess.Default.castle; ep = reference.Chess.Default.ep;
    half = reference.Chess.Default.half; full = reference.Chess.Default.full;
    key_lo = 0; key_hi = 0; ply = 0; null_floor = 0;
    undo = Array.make (capacity * undo_width) 0;
    history_lo = Array.make (capacity + 1) 0;
    history_hi = Array.make (capacity + 1) 0;
  } in
  for s = 0 to 63 do
    let piece = p.board.(s) in
    if piece >= 0 then (
      toggle_piece p piece s;
      if piece mod 6 = 5 then p.kings.(piece / 6) <- s)
  done;
  xor_key p (769 + p.castle);
  xor_key p (786 + p.ep);
  if p.side = 6 then xor_key p 768;
  record_history p;
  p

let fen p =
  let b = Buffer.create 90 in
  for r = 7 downto 0 do
    let empty = ref 0 in
    for f = 0 to 7 do
      let piece = p.board.((r lsl 3) + f) in
      if piece < 0 then incr empty
      else (
        if !empty > 0 then Buffer.add_char b (Char.chr (48 + !empty));
        empty := 0;
        Buffer.add_char b pieces.[piece])
    done;
    if !empty > 0 then Buffer.add_char b (Char.chr (48 + !empty));
    if r > 0 then Buffer.add_char b '/'
  done;
  Buffer.add_string b (if p.side = 0 then " w " else " b ");
  if p.castle = 0 then Buffer.add_char b '-'
  else for i = 0 to 3 do
    if p.castle land (1 lsl i) <> 0 then Buffer.add_char b "KQkq".[i]
  done;
  Printf.bprintf b " %s %d %d" (if p.ep < 0 then "-" else Chess.name p.ep) p.half p.full;
  Buffer.contents b

let save p m piece victim captured_square =
  if p.ply >= capacity then invalid_arg "position undo stack exhausted";
  let i = p.ply * undo_width in
  p.undo.(i) <- m;
  p.undo.(i + 1) <- piece;
  p.undo.(i + 2) <- victim;
  p.undo.(i + 3) <- captured_square;
  p.undo.(i + 4) <- p.castle;
  p.undo.(i + 5) <- p.ep;
  p.undo.(i + 6) <- p.half;
  p.undo.(i + 7) <- p.full;
  p.undo.(i + 8) <- p.key_lo;
  p.undo.(i + 9) <- p.key_hi;
  p.undo.(i + 10) <- p.kings.(0);
  p.undo.(i + 11) <- p.kings.(1);
  p.undo.(i + 12) <- p.null_floor

let clear_castle flags square =
  flags land lnot (match square with 0 -> 2 | 7 -> 1 | 56 -> 8 | 63 -> 4 | _ -> 0)

let make p m =
  let s = src m and d = dst m in
  let piece = p.board.(s) in
  let captured_square =
    if piece = p.side && d = p.ep then d + (if p.side = 0 then -8 else 8) else d
  in
  let victim = p.board.(captured_square) in
  save p m piece victim captured_square;
  xor_key p (769 + p.castle);
  xor_key p (786 + p.ep);
  remove p s;
  if victim >= 0 then remove p captured_square;
  add p (piece + promo m) d;
  if piece mod 6 = 5 && abs (d - s) = 2 then (
    let rook = if d > s then s + 3 else s - 4 in
    remove p rook;
    add p (p.side + 3) ((s + d) / 2));
  p.castle <- clear_castle (clear_castle p.castle s) d;
  if piece mod 6 = 5 then p.castle <- p.castle land lnot (3 lsl (p.side / 3));
  p.ep <- if piece = p.side && abs (d - s) = 16 then (d + s) / 2 else -1;
  p.half <- if piece = p.side || victim >= 0 then 0 else p.half + 1;
  p.full <- p.full + (p.side / 6);
  p.side <- 6 - p.side;
  xor_key p 768;
  xor_key p (769 + p.castle);
  xor_key p (786 + p.ep);
  p.ply <- p.ply + 1;
  record_history p

let make_null p =
  save p 0 (-1) (-1) (-1);
  xor_key p (786 + p.ep);
  p.ep <- -1;
  xor_key p 785;
  p.full <- p.full + (p.side / 6);
  (* A null move is a search device, not a legal game move or fifty-move tick. *)
  p.side <- 6 - p.side;
  xor_key p 768;
  p.ply <- p.ply + 1;
  p.null_floor <- p.ply;
  record_history p

let unmake p =
  if p.ply <= 0 then invalid_arg "unmake at root";
  p.history_lo.(p.ply) <- 0;
  p.history_hi.(p.ply) <- 0;
  p.ply <- p.ply - 1;
  let i = p.ply * undo_width in
  let m = p.undo.(i) and piece = p.undo.(i + 1) in
  p.side <- 6 - p.side;
  if piece >= 0 then (
    let s = src m and d = dst m in
    remove p d;
    add p piece s;
    if piece mod 6 = 5 && abs (d - s) = 2 then (
      remove p ((s + d) / 2);
      add p (p.side + 3) (if d > s then s + 3 else s - 4));
    let victim = p.undo.(i + 2) in
    if victim >= 0 then add p victim p.undo.(i + 3));
  p.castle <- p.undo.(i + 4);
  p.ep <- p.undo.(i + 5);
  p.half <- p.undo.(i + 6);
  p.full <- p.undo.(i + 7);
  p.key_lo <- p.undo.(i + 8);
  p.key_hi <- p.undo.(i + 9);
  p.kings.(0) <- p.undo.(i + 10);
  p.kings.(1) <- p.undo.(i + 11);
  p.null_floor <- p.undo.(i + 12);
  for j = 0 to undo_width - 1 do p.undo.(i + j) <- 0 done

let is_capture p m = p.board.(dst m) >= 0 || (p.board.(src m) = p.side && dst m = p.ep)

let emit p buffer count s d promotion =
  let m = encode s d promotion in
  let color = p.side in
  make p m;
  let legal = not (checked p color) in
  unmake p;
  if legal then (
    if count >= Array.length buffer then invalid_arg "move buffer exhausted";
    buffer.(count) <- m;
    count + 1)
  else count

let emit_pawn p buffer count s d =
  if d < 8 || d >= 56 then (
    let n = ref count in
    for promotion = 1 to 4 do n := emit p buffer !n s d promotion done;
    !n)
  else emit p buffer count s d 0

let enemy color piece = piece >= 0 && piece / 6 <> color / 6 && piece mod 6 <> 5

let generate_filtered tactical p buffer =
  let n = ref 0 in
  let color = p.side in
  for s = 0 to 63 do
    let piece = p.board.(s) in
    if piece >= color && piece < color + 6 then (
      let kind = piece - color in
      if kind = 0 then (
        let forward = if color = 0 then 8 else -8 in
        let d = s + forward in
        if d >= 0 && d < 64 then (
          if p.board.(d) < 0 && (not tactical || d < 8 || d >= 56) then (
            n := emit_pawn p buffer !n s d;
            if s lsr 3 = (if color = 0 then 1 else 6) && p.board.(d + forward) < 0
            then n := emit p buffer !n s (d + forward) 0);
          if s land 7 > 0 && (enemy color p.board.(d - 1) || d - 1 = p.ep)
          then n := emit_pawn p buffer !n s (d - 1);
          if s land 7 < 7 && (enemy color p.board.(d + 1) || d + 1 = p.ep)
          then n := emit_pawn p buffer !n s (d + 1)))
      else if kind = 1 || kind = 5 then (
        for direction = 0 to 7 do
          let d = if kind = 1 then knights.((s lsl 3) + direction)
            else next.((s lsl 3) + direction) in
          if d >= 0 && ((not tactical && p.board.(d) < 0) || enemy color p.board.(d))
          then n := emit p buffer !n s d 0
        done;
        if not tactical && kind = 5 && s = (if color = 0 then 4 else 60) && not (checked p color) then (
          let base = if color = 0 then 0 else 56 in
          if p.castle land (1 lsl (color / 3)) <> 0
             && p.board.(base + 7) = color + 3
             && p.board.(s + 1) < 0 && p.board.(s + 2) < 0
             && not (attacked p (6 - color) (s + 1))
          then n := emit p buffer !n s (s + 2) 0;
          if p.castle land (2 lsl (color / 3)) <> 0
             && p.board.(base) = color + 3
             && p.board.(s - 1) < 0 && p.board.(s - 2) < 0 && p.board.(s - 3) < 0
             && not (attacked p (6 - color) (s - 1))
          then n := emit p buffer !n s (s - 2) 0))
      else (
        let first = if kind = 3 then 4 else 0 in
        let last = if kind = 2 then 3 else 7 in
        for direction = first to last do
          let d = ref next.((s lsl 3) + direction) in
          while !d >= 0 && p.board.(!d) < 0 do
            if not tactical then n := emit p buffer !n s !d 0;
            d := next.((!d lsl 3) + direction)
          done;
          if !d >= 0 && enemy color p.board.(!d)
          then n := emit p buffer !n s !d 0
        done))
  done;
  !n

let generate p buffer = generate_filtered false p buffer
let generate_tactical p buffer = generate_filtered true p buffer

let uci m =
  Chess.name (src m) ^ Chess.name (dst m)
  ^ if promo m = 0 then "" else String.make 1 pieces.[6 + promo m]

let parse_move p text =
  let buffer = Array.make move_capacity 0 in
  let count = generate p buffer in
  let found = ref 0 in
  for i = 0 to count - 1 do if uci buffer.(i) = text then found := buffer.(i) done;
  if !found = 0 then invalid_arg ("illegal move " ^ text);
  !found

let is_repetition p =
  if p.null_floor > 0 then false
  else
    let n = ref 1 in
    let i = ref (p.ply - 2) in
    let first = max 0 (p.ply - p.half) in
    while !n < 3 && !i >= first do
      if p.history_lo.(!i) = p.history_lo.(p.ply)
         && p.history_hi.(!i) = p.history_hi.(p.ply) then incr n;
      i := !i - 2
    done;
    !n >= 3

(* Sufficient dead-material cases only. KNN-K and opposite-colour bishops are
   deliberately excluded: no automatic draw is inferred from inability to force. *)
let insufficient p =
  let minors = ref 0 and knights_count = ref 0 and bishops_color = ref (-1) in
  let possible = ref true in
  for s = 0 to 63 do
    let piece = p.board.(s) in
    if piece >= 0 then (
      match piece mod 6 with
      | 0 | 3 | 4 -> possible := false
      | 1 -> incr minors; incr knights_count
      | 2 ->
          incr minors;
          let color = ((s land 7) + (s lsr 3)) land 1 in
          if !bishops_color = -1 then bishops_color := color
          else if !bishops_color <> color then bishops_color := 2
      | _ -> ())
  done;
  !possible && (!minors <= 1 || (!knights_count = 0 && !bishops_color < 2))

let rec perft_into p buffers level depth =
  if depth = 0 then 1
  else
    let buffer = buffers.(level) in
    let count = generate p buffer in
    if depth = 1 then count
    else (
      let total = ref 0 in
      for i = 0 to count - 1 do
        make p buffer.(i);
        total := !total + perft_into p buffers (level + 1) (depth - 1);
        unmake p
      done;
      !total)

let perft p depth =
  if depth < 0 || p.ply + depth >= capacity then invalid_arg "invalid perft depth";
  let buffers = Array.init (max 1 depth) (fun _ -> Array.make move_capacity 0) in
  perft_into p buffers 0 depth

let divide p depth =
  if depth < 1 then invalid_arg "divide needs positive depth";
  let buffer = Array.make move_capacity 0 in
  let count = generate p buffer in
  let buffers = Array.init depth (fun _ -> Array.make move_capacity 0) in
  let result = ref [] in
  for i = 0 to count - 1 do
    let m = buffer.(i) in
    make p m;
    let leaves = perft_into p buffers 0 (depth - 1) in
    unmake p;
    result := (uci m, leaves) :: !result
  done;
  List.sort compare !result
