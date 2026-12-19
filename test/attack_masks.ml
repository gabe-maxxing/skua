(* A second attack calculation for tests. Start from the pieces and project
   entire sets of squares, while Chess.attacked walks back from one target. *)
open Engine.Chess

let ( ||| ) = Int64.logor
let ( &. ) = Int64.logand
let bit s = Int64.shift_left 1L s

(* Remove the departing edge before every horizontal step, even the second
   step of a knight jump. Logical shifts keep h8 from extending its sign. *)
let east b = Int64.shift_left (b &. 0x7f7f7f7f7f7f7f7fL) 1
let west b = Int64.shift_right_logical (b &. 0xfefefefefefefefeL) 1
let north b = Int64.shift_left b 8
let south b = Int64.shift_right_logical b 8
let horizontal b = east b ||| west b
let vertical b = north b ||| south b

(* Shift-And idea: each bit is an active square. A ray matches
   slider, zero or more empty squares, then a target. Include the first
   blocker in the attack set but only propagate through empty squares. *)
let rays empty pieces step =
  let rec advance active reached =
    if active = 0L then reached
    else
      let targets = step active in
      advance (targets &. empty) (reached ||| targets)
  in
  advance pieces 0L

let directions f steps =
  List.fold_left (fun acc step -> acc ||| f step) 0L steps

let attacks masks empty c =
  let pawn = masks.(c) and knight = masks.(c + 1) and king = masks.(c + 5) in
  let bishop = masks.(c + 2)
  and rook = masks.(c + 3)
  and queen = masks.(c + 4) in
  let straight =
    directions (rays empty (rook ||| queen)) [ east; west; north; south ]
  in
  let diagonal =
    directions
      (fun v ->
        directions
          (fun h -> rays empty (bishop ||| queen) (fun b -> v (h b)))
          [ east; west ])
      [ north; south ]
  in
  let pawns = horizontal ((if c = 0 then north else south) pawn) in
  (* Taking two steps the same way excludes a return to the source file/rank. *)
  let jumps =
    vertical (east (east knight) ||| west (west knight))
    ||| horizontal (north (north knight) ||| south (south knight))
  in
  let adjacent =
    horizontal king ||| vertical king ||| horizontal (vertical king)
  in
  pawns ||| jumps ||| adjacent ||| straight ||| diagonal

let check pos =
  let fen = Default.fen pos in
  let pair = Pair.of_fen fen in
  let masks = Array.make 12 0L in
  for s = 0 to 63 do
    let p = Default.at pos s in
    if p >= 0 then masks.(p) <- masks.(p) ||| bit s
  done;
  let empty = Int64.lognot (Array.fold_left Int64.logor 0L masks) in
  List.iter
    (fun c ->
      let all = attacks masks empty c in
      for s = 0 to 63 do
        let expected = all &. bit s <> 0L in
        let boxed = Default.attacked pos c s
        and split = Pair.attacked pair c s in
        if boxed <> expected || split <> expected then
          failwith
            (Printf.sprintf "%s, %c attacks %s: masks=%b boxed=%b split=%b" fen
               pieces.[c] (name s) expected boxed split)
      done)
    [ 0; 6 ]

let () =
  let positions = ref 0 in
  let visit pos =
    check pos;
    incr positions
  in
  In_channel.with_open_text Sys.argv.(1) (fun input ->
      In_channel.input_lines input
      |> List.iter (fun fen ->
             let pos = Default.of_fen fen in
             visit pos;
             Default.iter pos (fun _ child -> visit child)));
  if !positions = 0 then failwith "empty attack corpus";
  Printf.printf
    "Attack masks: %d positions, %d square/colour checks per layout\n"
    !positions
    (!positions * 64 * 2)
