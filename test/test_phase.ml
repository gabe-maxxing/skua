open Engine
module P = Position
let italian = "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2P2N2/PP1P1PPP/RNBQK2R w KQkq - 1 5"
let mirror = "rnbqk2r/pp1p1ppp/2p2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R b KQkq - 1 5"

let after move =
  let p = P.of_fen italian in
  P.make p (P.parse_move p move);
  -Evaluation.evaluate p

let score fen = Evaluation.evaluate (P.of_fen fen)
let () =
  let castle = after "e1g1" and h4 = after "h2h4" and g4 = after "g2g4" in
  Printf.printf "Italian after O-O %d, h4 %d, g4 %d\n%!" castle h4 g4;
  if castle <= max h4 g4 then failwith "king-side pawn race beats castling";
  if score italian <> score mirror then failwith "colour mirror";
  if score "7k/7p/8/8/3K4/8/P7/8 w - - 0 1"
     <= score "7k/7p/8/8/8/8/P7/K7 w - - 0 1"
  then failwith "central endgame king"

let () =
  for phase = 0 to 24 do
    if Evaluation.blend phase 24 0 <> phase ||
       Evaluation.blend phase (-19) 17 <> -Evaluation.blend phase 19 (-17)
    then failwith "phase interpolation"
  done;
  if Evaluation.blend 28 24 0 <> 24 then failwith "excess promoted material"

let () =
  let shield fen = Evaluation.shield (P.of_fen fen) 0 in
  let intact = shield "6k1/5ppp/8/8/8/8/5PPP/6K1 w - - 0 1" in
  let pushed = shield "6k1/5ppp/8/8/8/6P1/5P1P/6K1 w - - 0 1" in
  let missing = shield "6k1/5ppp/8/8/8/8/5P1P/6K1 w - - 0 1" in
  let opened = shield "6k1/5p1p/8/8/8/8/5P1P/6K1 w - - 0 1" in
  if not (intact > pushed && pushed > missing && missing > opened)
  then failwith "shield order";
  let p = P.of_fen "6k1/5ppp/8/8/8/8/5PPP/6K1 w - - 0 1" in
  if Evaluation.shield p 6 <> intact then failwith "shield colour";
  if Evaluation.blend 0 intact 0 <> 0 then failwith "endgame shield"
