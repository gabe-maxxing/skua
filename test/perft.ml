(* Chessprogramming Wiki, Perft Results, positions 1–6 including
   the colour-reversed position 4. https://www.chessprogramming.org/Perft_Results *)
open Engine.Chess

let cases =
  [
    ( "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
      [ 20; 400; 8902; 197281; 4865609 ] );
    ( "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
      [ 48; 2039; 97862; 4085603; 193690690 ] );
    ( "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",
      [ 14; 191; 2812; 43238; 674624 ] );
    ( "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1",
      [ 6; 264; 9467; 422333; 15833292 ] );
    ( "r2q1rk1/pP1p2pp/Q4n2/bbp1p3/Np6/1B3NBn/pPPP1PPP/R3K2R b KQ - 0 1",
      [ 6; 264; 9467; 422333; 15833292 ] );
    ( "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8",
      [ 44; 1486; 62379; 2103487; 89941194 ] );
    ( "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10",
      [ 46; 2079; 89890; 3894594; 164075551 ] );
  ]

let check label parse render count moves make unmake divide =
  let limit = if Sys.argv = [| Sys.argv.(0); "deep" |] then 5 else 4 in
  List.iter
    (fun (s, counts) ->
      let pos = parse s in
      assert (render pos = s);
      assert (count pos 0 = 1);
      List.iter
        (fun m ->
          let child, undo = make pos m in
          assert (render (parse (render child)) = render child);
          assert (render (unmake undo) = s);
          assert (render pos = s))
        (moves pos);
      assert (
        List.fold_left (fun sum (_, n) -> sum + n) 0 (divide pos 2)
        = List.nth counts 1);
      List.iteri
        (fun i expected ->
          if i < limit then
            let n = count pos (i + 1) in
            if n <> expected then
              failwith
                (Printf.sprintf "%s %s depth %d expected %d got %d" label s
                   (i + 1) expected n))
        counts)
    cases;
  Printf.printf "%s: %d positions through depth %d\n%!" label
    (List.length cases) limit

let () =
  let open Default in
  check "boxed" of_fen fen perft moves make unmake divide;
  let open Pair in
  check "split" of_fen fen perft moves make unmake divide

let () =
  let open Default in
  let transition before move expected =
    let pos = of_fen before in
    let selected = List.find (fun m -> uci m = move) (moves pos) in
    let next, undo = make pos selected in
    if fen next <> expected || fen (unmake undo) <> before then failwith move
  in
  transition start "e2e4"
    "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1";
  transition "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 3 8" "e8c8"
    "2kr3r/8/8/8/8/8/8/R3K2R w KQ - 4 9";
  transition "4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2" "e5d6"
    "4k3/8/3P4/8/8/8/8/4K3 b - - 0 2";
  transition "r3k3/1P6/8/8/8/8/8/4K3 w q - 0 1" "b7a8n"
    "N3k3/8/8/8/8/8/8/4K3 b - - 0 1";
  List.iter
    (fun s ->
      match of_fen s with
      | exception Invalid_argument _ -> ()
      | _ -> failwith ("accepted invalid FEN " ^ s))
    [ "8/8/8/8/8/8/8/8 w - - 0 1"; "8/8/8/8/8/8/8/k6K b - e6 0 2"; "bad" ]
