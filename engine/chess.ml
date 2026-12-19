let start = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
let pieces = "PNBRQKpnbrqk"
let file s = s mod 8
let rank s = s / 8
let square f r = (8 * r) + f
let name s = Printf.sprintf "%c%d" (Char.chr (97 + file s)) (1 + rank s)
let opposite c = 6 - c
let forward c = if c = 0 then 1 else -1
let home c = if c = 0 then 0 else 56
let rights = "KQkq"
let right c short = 1 lsl ((c / 3) + if short then 0 else 1)
let diagonals = [ (1, 1); (1, -1); (-1, 1); (-1, -1) ]
let straight = [ (1, 0); (-1, 0); (0, 1); (0, -1) ]
let adjacent = diagonals @ straight

let knights =
  [ (1, 2); (2, 1); (-1, 2); (-2, 1); (1, -2); (2, -1); (-1, -2); (-2, -1) ]

(* Check both coordinates before flattening so rays never wrap files. *)
let step s (df, dr) =
  let f = file s + df and r = rank s + dr in
  if f < 0 || f > 7 || r < 0 || r > 7 then -1 else square f r

type move = { src : int; dst : int; promo : int }

let uci m =
  name m.src ^ name m.dst
  ^ if m.promo = 0 then "" else String.make 1 pieces.[6 + m.promo]

module Make (B : Bitboard.S) = struct
  (* Each side owns six piece masks, indexed pawn through king.
     Updates copy the twelve slots. Unmake restores the previous record. *)
  type position = {
    boards : B.t array;
    side : int;
    castle : int;
    ep : int;
    half : int;
    full : int;
  }

  let toggle boards p s = boards.(p) <- B.toggle boards.(p) s

  let at pos s =
    let rec find p =
      if p = 12 then -1 else if B.has pos.boards.(p) s then p else find (p + 1)
    in
    find 0

  let of_fen fen =
    let bad () = invalid_arg "invalid FEN" in
    match String.split_on_char ' ' fen with
    | [ layout; turn; flags; target; half; full ] ->
        let side = match turn with "w" -> 0 | "b" -> 6 | _ -> bad () in
        let boards = Array.make 12 B.empty in
        let rows = String.split_on_char '/' layout in
        if List.length rows <> 8 then bad ();
        let kings = Array.make 2 0 in
        List.iteri
          (fun i row ->
            let f = ref 0 and digit = ref false in
            String.iter
              (fun ch ->
                if ch >= '1' && ch <= '8' then (
                  if !digit then bad ();
                  digit := true;
                  f := !f + Char.code ch - 48)
                else (
                  digit := false;
                  let p =
                    match String.index_opt pieces ch with
                    | Some p -> p
                    | None -> bad ()
                  in
                  if !f >= 8 || (p mod 6 = 0 && (i = 0 || i = 7)) then bad ();
                  if p mod 6 = 5 then kings.(p / 6) <- kings.(p / 6) + 1;
                  toggle boards p (square !f (7 - i));
                  incr f))
              row;
            if !f <> 8 then bad ())
          rows;
        if kings <> [| 1; 1 |] then bad ();
        let castle =
          if flags = "-" then 0
          else (
            if flags = "" then bad ();
            String.fold_left
              (fun a ch ->
                match String.index_opt rights ch with
                | Some i when a land (1 lsl i) = 0 -> a lor (1 lsl i)
                | _ -> bad ())
              0 flags)
        in
        let ep =
          if target = "-" then -1
          else (
            if
              String.length target <> 2
              || target.[0] < 'a'
              || target.[0] > 'h'
              || target.[1] <> if side = 0 then '6' else '3'
            then bad ();
            square (Char.code target.[0] - 97) (Char.code target.[1] - 49))
        in
        let number s =
          if not (String.for_all (function '0' .. '9' -> true | _ -> false) s)
          then bad ();
          match int_of_string_opt s with Some n when n >= 0 -> n | _ -> bad ()
        in
        let half = number half and full = number full in
        if full = 0 then bad ();
        let pos = { boards; side; castle; ep; half; full } in
        if
          ep >= 0
          && (at pos ep <> -1
             || at pos (ep - (8 * forward side)) <> opposite side)
        then bad ();
        pos
    | _ -> bad ()

  let fen pos =
    let b = Buffer.create 90 in
    let put = Buffer.add_char b in
    for r = 7 downto 0 do
      let gap = ref 0 in
      let flush () =
        if !gap > 0 then (
          put (Char.chr (48 + !gap));
          gap := 0)
      in
      for f = 0 to 7 do
        let p = at pos (square f r) in
        if p < 0 then incr gap
        else (
          flush ();
          put pieces.[p])
      done;
      flush ();
      if r > 0 then put '/'
    done;
    Buffer.add_string b (if pos.side = 0 then " w " else " b ");
    if pos.castle = 0 then put '-'
    else
      String.iteri
        (fun i ch -> if pos.castle land (1 lsl i) <> 0 then put ch)
        rights;
    Printf.bprintf b " %s %d %d"
      (if pos.ep < 0 then "-" else name pos.ep)
      pos.half pos.full;
    Buffer.contents b

  (* Trace attacks backwards from the king. Pinned enemies still attack.
     A slider can only attack from the first occupied square on its ray. *)
  let attacked pos c s =
    let near kind dirs =
      List.exists
        (fun d ->
          let t = step s d in
          t >= 0 && B.has pos.boards.(c + kind) t)
        dirs
    in
    let ray kind d =
      let rec walk u =
        let t = step u d in
        t >= 0
        &&
        let p = at pos t in
        if p < 0 then walk t else p = c + kind || p = c + 4
      in
      walk s
    in
    near 0 [ (1, -forward c); (-1, -forward c) ]
    || near 1 knights || near 5 adjacent
    || List.exists (ray 2) diagonals
    || List.exists (ray 3) straight

  let checked pos c =
    let rec king s = if B.has pos.boards.(c + 5) s then s else king (s + 1) in
    attacked pos (opposite c) (king 0)

  let make pos m =
    let c = pos.side and boards = Array.copy pos.boards in
    let p = at pos m.src in
    (* En passant vacates two squares, potentially opening a rook line. *)
    let capture =
      if p = c && m.dst = pos.ep then m.dst - (8 * forward c) else m.dst
    in
    let victim = at pos capture in
    toggle boards p m.src;
    if victim >= 0 then toggle boards victim capture;
    toggle boards (p + m.promo) m.dst;
    if p = c + 5 && abs (m.dst - m.src) = 2 then (
      toggle boards (c + 3) (home c + if m.dst > m.src then 7 else 0);
      toggle boards (c + 3) ((m.src + m.dst) / 2));
    (* Touching a rook corner also covers capture of an unmoved rook. *)
    let clear flags s =
      flags
      land lnot (match s with 0 -> 2 | 7 -> 1 | 56 -> 8 | 63 -> 4 | _ -> 0)
    in
    let castle = clear (clear pos.castle m.src) m.dst in
    let castle =
      if p = c + 5 then castle land lnot (3 lsl (c / 3)) else castle
    in
    let ep =
      if p = c && abs (m.dst - m.src) = 16 then (m.dst + m.src) / 2 else -1
    in
    let next =
      {
        boards;
        side = opposite c;
        castle;
        ep;
        half = (if p = c || victim >= 0 then 0 else pos.half + 1);
        full = pos.full + (c / 6);
      }
    in
    (next, pos)

  let unmake previous = previous

  let iter pos visit =
    let c = pos.side in
    let enemy p = p >= 0 && p / 6 <> c / 6 && p mod 6 <> 5 in
    let generate src p =
      (* One legality filter covers pins, check evasions and discovered attacks. *)
      let emit dst promo =
        let m = { src; dst; promo } in
        let child, _ = make pos m in
        if not (checked child c) then visit m child
      in
      let slide repeat d =
        let rec walk s =
          let t = step s d in
          if t >= 0 then
            let q = at pos t in
            if q < 0 then (
              emit t 0;
              if repeat then walk t)
            else if enemy q then emit t 0
        in
        walk src
      in
      let pawn () =
        let push t =
          if rank t = 0 || rank t = 7 then List.iter (emit t) [ 1; 2; 3; 4 ]
          else emit t 0
        in
        let d = forward c in
        let one = step src (0, d) in
        if one >= 0 && at pos one < 0 then (
          push one;
          if rank src = if c = 0 then 1 else 6 then
            let two = one + (8 * d) in
            if at pos two < 0 then push two);
        List.iter
          (fun f ->
            let t = step src (f, d) in
            if t >= 0 && (t = pos.ep || enemy (at pos t)) then push t)
          [ -1; 1 ]
      in
      let castle short =
        let dir = if short then 1 else -1 in
        let rook = home c + if short then 7 else 0 in
        (* The final square is checked by emit after both pieces move. *)
        if
          src = home c + 4
          && pos.castle land right c short <> 0
          && at pos rook = c + 3
          && at pos (src + dir) < 0
          && at pos (src + (2 * dir)) < 0
          && (short || at pos (src - 3) < 0)
          && (not (attacked pos (opposite c) src))
          && not (attacked pos (opposite c) (src + dir))
        then emit (src + (2 * dir)) 0
      in
      match p - c with
      | 0 -> pawn ()
      | 1 -> List.iter (slide false) knights
      | 2 -> List.iter (slide true) diagonals
      | 3 -> List.iter (slide true) straight
      | 4 -> List.iter (slide true) adjacent
      | _ ->
          List.iter (slide false) adjacent;
          castle true;
          castle false
    in
    for s = 0 to 63 do
      let p = at pos s in
      if p >= c && p < c + 6 then generate s p
    done

  let moves pos =
    let acc = ref [] in
    iter pos (fun m _ -> acc := m :: !acc);
    List.sort (fun a b -> String.compare (uci a) (uci b)) !acc

  let rec perft pos depth =
    if depth < 0 then invalid_arg "negative depth";
    if depth = 0 then 1
    else
      let count = ref 0 in
      iter pos (fun _ child -> count := !count + perft child (depth - 1));
      !count

  let divide pos depth =
    if depth < 1 then invalid_arg "divide needs positive depth";
    List.map
      (fun m -> (uci m, perft (fst (make pos m)) (depth - 1)))
      (moves pos)
end

module Default = Make (Bitboard.Boxed)
module Pair = Make (Bitboard.Split)
