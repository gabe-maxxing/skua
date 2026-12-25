module P = Engine.Position
module C = Engine.Chess

(* Oracle counts are the unchanged Phase-0 fixtures in test/perft.ml. The new
   mutable engine must match them without relying on search or pruning. *)
let cases = [|
  (P.start, [|20; 400; 8902; 197281|]);
  ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
   [|48; 2039; 97862; 4085603|]);
  ("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", [|14; 191; 2812; 43238|]);
  ("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1",
   [|6; 264; 9467; 422333|]);
  ("r2q1rk1/pP1p2pp/Q4n2/bbp1p3/Np6/1B3NBn/pPPP1PPP/R3K2R b KQ - 0 1",
   [|6; 264; 9467; 422333|]);
  ("rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8",
   [|44; 1486; 62379; 2103487|]);
  ("r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10",
   [|46; 2079; 89890; 3894594|]);
|]

let ensure condition message = if not condition then failwith message
let hash_checks = ref 0
let roundtrip_checks = ref 0
let state p = Marshal.to_string p [Marshal.No_sharing]

let check_hash p =
  ensure (P.hash_ok p) ("Zobrist mismatch: " ^ P.fen p);
  for piece = 0 to 11 do
    let lo = ref 0 and hi = ref 0 in
    for s = 0 to 63 do
      if p.P.board.(s) = piece then
        if s < 32 then lo := !lo lor (1 lsl s)
        else hi := !hi lor (1 lsl (s - 32))
    done;
    ensure (p.P.masks_lo.(piece) = !lo && p.P.masks_hi.(piece) = !hi)
      "piece masks disagree with mailbox"
  done;
  ensure (p.P.board.(p.P.kings.(0)) = 5 && p.P.board.(p.P.kings.(1)) = 11)
    "king cache mismatch";
  incr hash_checks

let rec check_tree p buffers depth =
  check_hash p;
  if depth > 0 then (
    let buffer = buffers.(depth) in
    let count = P.generate p buffer in
    let parent = P.fen p and lo = p.P.key_lo and hi = p.P.key_hi in
    for i = 0 to count - 1 do
      P.make p buffer.(i);
      check_tree p buffers (depth - 1);
      P.unmake p;
      check_hash p;
      ensure (P.fen p = parent && p.P.key_lo = lo && p.P.key_hi = hi)
        "recursive make/unmake mismatch";
      incr roundtrip_checks
    done)

let test_perft () =
  let count_checks = ref 0 and divide_checks = ref 0 in
  Array.iter (fun (text, counts) ->
      let p = P.of_fen text in
      let original = state p in
      ensure (P.fen p = text) "FEN round-trip failed";
      ensure (P.perft p 0 = 1) "depth-zero perft";
      Array.iteri (fun i expected ->
          let depth = i + 1 in
          let got = P.perft p depth in
          ensure (got = expected)
            (Printf.sprintf "perft depth %d expected %d got %d: %s" depth expected got text);
          ensure (state p = original) "perft changed full position state";
          incr count_checks) counts;
      let ref_pos = C.Default.of_fen text in
      let wanted = List.sort compare (C.Default.divide ref_pos 2) in
      ensure (P.divide p 2 = wanted) "per-move divide disagrees with reference";
      ensure (state p = original) "divide changed full position state";
      incr divide_checks;
      let buffers = Array.init 3 (fun _ -> Array.make P.move_capacity 0) in
      check_tree p buffers 2;
      ensure (state p = original) "hash walk changed full position state") cases;
  (!count_checks, !divide_checks)

let transition before move after =
  let p = P.of_fen before in
  let original = state p in
  P.make p (P.parse_move p move);
  check_hash p;
  ensure (P.fen p = after) ("wrong state transition " ^ move);
  P.unmake p;
  check_hash p;
  ensure (state p = original) ("full-state round-trip " ^ move);
  incr roundtrip_checks

let test_transitions () =
  transition P.start "e2e4"
    "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1";
  transition "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 3 8" "e8c8"
    "2kr3r/8/8/8/8/8/8/R3K2R w KQ - 4 9";
  transition "4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2" "e5d6"
    "4k3/8/3P4/8/8/8/8/4K3 b - - 0 2";
  transition "r3k3/1P6/8/8/8/8/8/4K3 w q - 0 1" "b7a8n"
    "N3k3/8/8/8/8/8/8/4K3 b - - 0 1";
  let p = P.of_fen "4k3/8/8/3pP3/8/8/8/4K3 w - d6 17 2" in
  let original = state p in
  P.make_null p; check_hash p;
  ensure (p.P.ep = -1 && p.P.half = 17 && p.P.null_floor > 0) "null state";
  let buffer = Array.make P.move_capacity 0 in
  let count = P.generate p buffer in
  ensure (count > 0) "null child without moves";
  P.make p buffer.(0); check_hash p;
  ensure (not (P.is_repetition p)) "null subtree repetition";
  P.unmake p; check_hash p;
  P.unmake p; check_hash p;
  ensure (state p = original) "null full-state round-trip";
  incr roundtrip_checks

let test_random_walks () =
  let rng = Random.State.make [|0x534b; 0x5541; 0x7631|] in
  let visited = ref 0 in
  for game = 0 to 7 do
    let p = P.of_fen P.start in
    let original = state p in
    let buffer = Array.make P.move_capacity 0 in
    let moves_left = ref true in
    while p.P.ply < 128 && !moves_left do
      let count = P.generate p buffer in
      if count = 0 then moves_left := false
      else (
        let m = buffer.(Random.State.int rng count) in
        let before = state p in
        P.make p m; check_hash p;
        let ref_pos = C.Default.of_fen (P.fen p) in
        let wanted = List.map C.uci (C.Default.moves ref_pos) in
        let actual_buf = Array.make P.move_capacity 0 in
        let n = P.generate p actual_buf in
        let actual = List.init n (fun i -> P.uci actual_buf.(i)) |> List.sort String.compare in
        ensure (actual = wanted) (Printf.sprintf "move oracle disagreement game %d" game);
        P.unmake p; check_hash p;
        ensure (state p = before) "random full-state round-trip";
        P.make p m; check_hash p;
        incr roundtrip_checks;
        incr visited)
    done;
    while p.P.ply > 0 do P.unmake p; check_hash p done;
    ensure (state p = original) "random walk did not restore root"
  done;
  !visited

let test_repetition () =
  let p = P.of_fen P.start in
  let apply s = P.make p (P.parse_move p s) in
  List.iter apply ["g1f3";"g8f6";"f3g1";"f6g8"];
  ensure (not (P.is_repetition p)) "two occurrences incorrectly count as threefold";
  List.iter apply ["g1f3";"g8f6";"f3g1";"f6g8"];
  ensure (P.is_repetition p) "threefold repetition missed";
  P.make_null p;
  ensure (not (P.is_repetition p)) "null repetition guard";
  P.unmake p;
  ensure (P.is_repetition p) "repetition guard not restored";
  let ep = P.of_fen "4k3/8/8/r4pPK/8/8/8/8 w - f6 0 2" in
  let no_ep = P.of_fen "4k3/8/8/r4pPK/8/8/8/8 w - - 0 2" in
  ensure (not (P.legal_ep ep)) "pinned EP accepted";
  ensure (ep.P.history_lo.(0) = no_ep.P.history_lo.(0)
          && ep.P.history_hi.(0) = no_ep.P.history_hi.(0)) "irrelevant EP repetition key";
  let ep = P.of_fen "4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2" in
  let no_ep = P.of_fen "4k3/8/8/3pP3/8/8/8/4K3 w - - 0 2" in
  ensure (P.legal_ep ep) "legal EP missed";
  ensure (ep.P.history_lo.(0) <> no_ep.P.history_lo.(0)
          || ep.P.history_hi.(0) <> no_ep.P.history_hi.(0)) "relevant EP repetition key";
  List.iter (fun fen -> ensure (P.insufficient (P.of_fen fen)) "dead material missed")
    ["4k3/8/8/8/8/8/8/4K3 w - - 0 1";
     "4k3/8/8/8/8/8/8/3BK3 w - - 0 1";
     "4k3/8/8/8/8/8/8/3NK3 w - - 0 1"];
  ensure (not (P.insufficient (P.of_fen "4k3/8/8/8/8/8/8/2NNK3 w - - 0 1")))
    "KNN-K incorrectly declared dead"

(* Account for the measuring call itself by subtracting an empty measurement.
   No FEN strings, output, setup, GC-stat records or buffer allocation inside the
   measured kernel. Both kernels are warmed before the measurement. *)
let measure_allocations () =
  let p = P.of_fen P.start in
  let buffer = Array.make P.move_capacity 0 in
  let count = P.generate p buffer in
  let m = buffer.(0) in
  let buffers = Array.init 3 (fun _ -> Array.make P.move_capacity 0) in
  for _ = 1 to 1000 do P.make p m; P.unmake p done;
  ignore (P.perft_into p buffers 0 3);
  Gc.full_major ();
  let before_empty = Gc.allocated_bytes () in
  let after_empty = Gc.allocated_bytes () in
  let overhead = after_empty -. before_empty in
  let before = Gc.allocated_bytes () in
  for _ = 1 to 10000 do P.make p m; P.unmake p done;
  let after = Gc.allocated_bytes () in
  let make_bytes = max 0. (after -. before -. overhead) in
  let before = Gc.allocated_bytes () in
  let leaves = P.perft_into p buffers 0 3 in
  let after = Gc.allocated_bytes () in
  let perft_bytes = max 0. (after -. before -. overhead) in
  ensure (count = 20 && leaves = 8902) "allocation workload changed";
  ensure (make_bytes = 0. && perft_bytes = 0.) "native hot kernel allocated";
  (make_bytes /. 8., perft_bytes /. 8.)

let () =
  let count_checks, divide_checks = test_perft () in
  test_transitions ();
  let random_positions = test_random_walks () in
  test_repetition ();
  let make_words, perft_words = measure_allocations () in
  let json = Array.exists ((=) "--json") Sys.argv in
  if json then
    Printf.printf
      "{\"perft_ok\":true,\"roundtrip_ok\":true,\"zobrist_ok\":true,\"perft_positions\":%d,\"perft_checks\":%d,\"perft_max_depth\":4,\"divide_checks\":%d,\"hash_checks\":%d,\"roundtrip_checks\":%d,\"random_oracle_positions\":%d,\"zobrist_seed\":\"%s\",\"native_make_unmake_10000_allocated_words\":%.0f,\"native_perft3_allocated_words\":%.0f,\"formal_proof\":false}\n%!"
      (Array.length cases) count_checks divide_checks !hash_checks !roundtrip_checks
      random_positions P.zobrist_seed make_words perft_words
  else
    Printf.printf "invariants: %d perft counts, %d divide maps, %d hashes, %d round-trips, %d randomized oracle positions; native kernel allocated words make/unmake=%.0f perft=%.0f\n%!"
      count_checks divide_checks !hash_checks !roundtrip_checks random_positions make_words perft_words
