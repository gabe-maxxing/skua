open Engine

module P = Position
module S = Search
module T = Transposition

let ensure condition message = if not condition then failwith message
let state p = Marshal.to_string p [Marshal.No_sharing]
let ignore_iteration (_ : S.t) = ()
let make_search ?(config = S.default_config ()) p =
  S.create p (T.create 1) config (Atomic.make false)

(* Exhaustive reference: no alpha/beta windows, TT, move ordering, reductions,
   or null moves. Its leaves use the same explicitly bounded quiescence policy
   and evaluation. Rule generation itself has separate perft/oracle tests. *)
let reference_score p depth =
  let buffers = Array.init S.max_ply (fun _ -> Array.make P.move_capacity 0) in
  let rec qsearch ply qply =
    let checked = P.checked p p.P.side in
    let n = P.generate p buffers.(ply) in
    if n = 0 then (if checked then -S.mate + ply else 0)
    else if S.draw p then 0
    else if ply >= S.max_ply - 2 then Evaluation.evaluate p
    else (
      let best = ref (if checked then -S.infinity else Evaluation.evaluate p) in
      for i = 0 to n - 1 do
        let m = buffers.(ply).(i) in
        let tactical = P.is_capture p m || P.promo m <> 0 in
        if checked || tactical || qply < 2 then (
          P.make p m;
          if checked || tactical || P.checked p p.P.side then
            best := max !best (-qsearch (ply + 1) (qply + 1));
          P.unmake p)
      done;
      !best)
  and exhaustive ply remaining =
    if remaining = 0 then qsearch ply 0
    else (
      let checked = P.checked p p.P.side in
      let n = P.generate p buffers.(ply) in
      if n = 0 then (if checked then -S.mate + ply else 0)
      else if S.draw p then 0
      else (
        let best = ref (-S.infinity) in
        for i = 0 to n - 1 do
          P.make p buffers.(ply).(i);
          best := max !best (-exhaustive (ply + 1) (remaining - 1));
          P.unmake p
        done;
        !best))
  in
  exhaustive 0 depth

let check_pv s =
  let p = s.S.pos in
  let before = state p in
  let root = p.P.ply in
  let moves = Array.make P.move_capacity 0 in
  for i = 0 to s.S.best_pv_length - 1 do
    let count = P.generate p moves in
    let found = ref false in
    for j = 0 to count - 1 do
      if moves.(j) = s.S.best_pv.(i) then found := true
    done;
    ensure !found "search emitted an illegal principal variation";
    P.make p s.S.best_pv.(i)
  done;
  while p.P.ply > root do P.unmake p done;
  ensure (state p = before) "PV validation did not restore its position"

let run ?(depth = 3) ?(nodes = 0) s =
  let before = state s.S.pos in
  S.run s ~depth ~nodes ~on_iteration:ignore_iteration;
  ensure (state s.S.pos = before) "search changed complete root state";
  check_pv s

let exhaustive_cases = [|
  (P.start, 1);
  ("8/5k2/8/3p4/3P4/4K3/8/8 w - - 0 1", 3);
  ("4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1", 3);
  ("4k3/8/8/8/8/8/4r3/3RK3 w - - 0 1", 2);
  ("7k/5Q2/6K1/8/8/8/8/8 w - - 99 1", 2);
|]

let test_exhaustive () =
  Array.iter (fun (fen, depth) ->
      let p = P.of_fen fen in
      let before = state p in
      let expected = reference_score p depth in
      ensure (state p = before) "exhaustive control changed root";
      let s = make_search p in
      run ~depth s;
      ensure (not s.S.aborted && s.S.completed_depth = depth)
        "unlimited reference comparison aborted";
      ensure (s.S.best_score = expected)
        (Printf.sprintf "PVS/reference mismatch: %s: depth %d expected %d got %d"
           fen depth expected s.S.best_score)) exhaustive_cases

let test_terminals () =
  let check fen expected no_move =
    let s = make_search (P.of_fen fen) in
    run s;
    ensure (s.S.best_score = expected) "terminal/fifty-move score mismatch";
    ensure ((s.S.best_move = 0) = no_move) "terminal bestmove mismatch"
  in
  check "7k/6Q1/6K1/8/8/8/8/8 b - - 100 1" (-S.mate) true;
  check "7k/5Q2/6K1/8/8/8/8/8 b - - 100 1" 0 true;
  check "7k/5Q2/6K1/8/8/8/8/8 w - - 99 1" (S.mate - 1) false;
  check "4k3/8/8/8/8/8/8/4K3 w - - 0 1" 0 false;
  check "4k3/8/8/8/8/8/8/3RK3 w - - 100 1" 0 false;
  let p = P.of_fen P.start in
  List.iter (fun text -> P.make p (P.parse_move p text))
    ["g1f3"; "g8f6"; "f3g1"; "f6g8";
     "g1f3"; "g8f6"; "f3g1"; "f6g8"];
  let s = make_search p in
  run s;
  ensure (s.S.best_score = 0 && s.S.nodes = 0) "threefold root not recognized"

let test_budgets () =
  List.iter (fun nodes ->
      let s = make_search (P.of_fen P.start) in
      run ~depth:8 ~nodes s;
      ensure (s.S.aborted && s.S.nodes = nodes) "strict node budget not respected";
      ensure (s.S.best_move <> 0) "budget-limited search lost legal fallback")
    [1; 17; 257; 1001];
  let p = P.of_fen P.start in
  List.iter (fun text -> P.make p (P.parse_move p text)) ["e2e4"; "e7e5"; "g1f3"];
  let s = make_search p in
  Atomic.set s.S.stop true;
  run ~depth:8 s;
  ensure (s.S.aborted && s.S.nodes = 0) "pre-cancelled search traversed nodes";
  Atomic.set s.S.stop false;
  let before = state p in
  S.run s ~depth:8 ~nodes:0 ~on_iteration:(fun _ -> Atomic.set s.S.stop true);
  ensure (s.S.completed_depth = 1 && s.S.aborted) "iteration cancellation ignored";
  ensure (state p = before) "cancelled nonzero-history root was not restored";
  check_pv s

let test_determinism () =
  let one () =
    let s = make_search (P.of_fen P.start) in
    run ~depth:3 s;
    (s.S.best_move, s.S.best_score, s.S.nodes, s.S.qnodes,
     Array.sub s.S.best_pv 0 s.S.best_pv_length)
  in
  ensure (one () = one ()) "fresh-TT search is not deterministic"

let probe p tt depth alpha beta =
  let s = S.create p tt (S.default_config ()) (Atomic.make false) in
  let before = state p in
  S.reset s 0;
  let score = S.negamax s depth alpha beta 0 true false in
  ensure (state p = before) "TT probe changed root";
  (score, s.S.nodes, s.S.tt_hits)

let test_tt () =
  let p = P.of_fen P.start in
  let tt = T.create 1 in
  ensure (tt.T.bytes <= 1024 * 1024) "Hash=1 exceeds table budget";
  List.iter (fun score ->
      for ply = 0 to 20 do
        ensure (T.from_table (T.to_table score ply) ply = score)
          "TT mate score round-trip"
      done) [-S.mate + 7; -123; 0; 456; S.mate - 7];
  ensure (T.from_table (T.to_table (S.mate - 5) 3) 7 = S.mate - 9)
    "winning mate distance is root-dependent";
  ensure (T.from_table (T.to_table (-S.mate + 5) 3) 7 = -S.mate + 9)
    "losing mate distance is root-dependent";
  let fixture bound score alpha beta expected_hit =
    T.clear tt;
    T.store tt p 8 score bound 0 0;
    let got, nodes, hits = probe p tt 2 alpha beta in
    if expected_hit then (
      ensure (got = score && nodes = 1 && hits = 1) "qualified TT bound rejected")
    else ensure (nodes > 1) "non-qualifying TT bound cut search"
  in
  fixture T.exact 1234 (-S.infinity) S.infinity true;
  fixture T.lower 1234 (-100) 500 true;
  fixture T.upper (-1234) (-500) 100 true;
  fixture T.lower (-1234) (-100) 500 false;
  fixture T.upper 1234 (-500) 100 false;
  T.clear tt;
  T.store tt p 1 1234 T.exact 0 0;
  let _, nodes, _ = probe p tt 2 (-S.infinity) S.infinity in
  ensure (nodes > 1) "shallow TT entry answered a deeper search";
  T.clear tt;
  T.store tt p 8 1234 T.exact 0 0;
  let slot = T.index tt p in
  tt.T.hi.(slot) <- tt.T.hi.(slot) lxor 1;
  ensure (not (T.matches tt p slot)) "TT ignored high half of full key";
  let _, nodes, _ = probe p tt 2 (-S.infinity) S.infinity in
  ensure (nodes > 1) "TT index collision reused unrelated score";
  let reversible = P.of_fen
      "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 87 1" in
  ensure (p.P.key_lo = reversible.P.key_lo && p.P.key_hi = reversible.P.key_hi)
    "halfmove exclusion fixture no longer shares a key";
  T.clear tt;
  T.store tt p 8 1234 T.exact 0 0;
  let got, nodes, _ = probe reversible tt 2 (-S.infinity) S.infinity in
  ensure (got <> 1234 && nodes > 1) "TT omitted halfmove context guard";
  T.clear tt;
  T.store tt reversible 8 1234 T.exact 0 0;
  let got, nodes, _ = probe p tt 2 (-S.infinity) S.infinity in
  ensure (got <> 1234 && nodes > 1) "TT reused a stored reversible-history score";
  P.make_null p;
  T.clear tt;
  T.store tt p 8 1234 T.exact 0 0;
  let legal_context = P.of_fen (P.fen p) in
  let got, nodes, _ = probe legal_context tt 2 (-S.infinity) S.infinity in
  ensure (got <> 1234 && nodes > 1) "TT reused a score from a null subtree";
  P.unmake p;
  List.iter (fun text -> P.make p (P.parse_move p text))
    ["g1f3"; "g8f6"; "f3g1"; "f6g8"];
  T.clear tt;
  let reset_clock = P.of_fen P.start in
  T.store tt reset_clock 8 1234 T.exact 0 0;
  let got, nodes, _ = probe p tt 2 (-S.infinity) S.infinity in
  ensure (got <> 1234 && nodes > 1) "TT reused a score across repetition history"

let test_cuts () =
  for bits = 1 to 7 do
    let config : S.config = {
      nmp = bits land 1 <> 0; lmr = bits land 2 <> 0; futility = bits land 4 <> 0
    } in
    let s = make_search ~config (P.of_fen P.start) in
    run ~depth:5 ~nodes:50000 s;
    ensure (s.S.nodes <= 50000 && not s.S.aborted && s.S.completed_depth = 5)
      "cut combination did not finish its bounded fixture";
    ensure (s.S.best_move <> 0) "cut combination returned no legal move";
    ensure ((s.S.nmp_cuts > 0) = config.nmp) "NMP switch was not exercised";
    ensure ((s.S.lmr_searches > 0) = config.lmr) "LMR switch was not exercised";
    ensure ((s.S.futility_skips > 0) = config.futility) "futility switch was not exercised"
  done

(* Warm all buffers before measuring. Subtract the empty GC measurement's own
   fixed overhead. Neither callbacks, clocks, output nor setup enter the measured
   native recursion. This is measured allocation, not a proof over all inputs. *)
let test_native_allocation config depth =
  let s = make_search ~config (P.of_fen P.start) in
  S.reset s 0;
  ignore (S.negamax s depth (-S.infinity) S.infinity 0 true true);
  S.reset s 0;
  T.clear s.S.tt;
  Gc.full_major ();
  let before_empty = Gc.allocated_bytes () in
  let after_empty = Gc.allocated_bytes () in
  let overhead = after_empty -. before_empty in
  let before = Gc.allocated_bytes () in
  let score = S.negamax s depth (-S.infinity) S.infinity 0 true true in
  let after = Gc.allocated_bytes () in
  let bytes = max 0. (after -. before -. overhead) in
  ensure (s.S.nodes > 100 && abs score < S.mate) "allocation workload changed";
  ensure (bytes = 0.)
    (Printf.sprintf "native search recursion allocated %.0f bytes" bytes);
  (s.S.nodes, bytes /. 8.)

let () =
  test_exhaustive ();
  test_terminals ();
  test_budgets ();
  test_determinism ();
  test_tt ();
  test_cuts ();
  let nodes, words = test_native_allocation (S.default_config ()) 3 in
  let cuts_nodes, cuts_words =
    test_native_allocation { S.nmp = true; lmr = true; futility = true } 5 in
  if Array.exists ((=) "--json") Sys.argv then
    Printf.printf
      "{\"search_ok\":true,\"pvs_reference_ok\":true,\"exhaustive_pvs_cases\":%d,\"exhaustive_depths\":[1,3,3,2,2],\"terminals_ok\":true,\"budget_cancel_ok\":true,\"strict_node_budgets\":[1,17,257,1001],\"pv_legality_ok\":true,\"determinism_ok\":true,\"tt_bounds_context_ok\":true,\"cut_configurations_checked\":7,\"native_search_depth\":3,\"native_search_nodes\":%d,\"native_search_allocated_words\":%.0f,\"native_search_cuts_depth\":5,\"native_search_cuts_nodes\":%d,\"native_search_cuts_allocated_words\":%.0f,\"allocation_scope\":\"warmed native negamax with fresh TT, cuts-off depth 3 and all-cuts depth 5; excludes setup, clocks, protocol and reporting\",\"formal_proof\":false}\n%!"
      (Array.length exhaustive_cases) nodes words cuts_nodes cuts_words
  else
    Printf.printf
      "search: %d exhaustive PVS comparisons; terminal/draw/budget/PV/determinism/TT/context tests; 7 exercised cut combinations; native recursion cuts-off(depth3)=%d nodes/%.0f words, cuts-on(depth5)=%d nodes/%.0f words\n%!"
      (Array.length exhaustive_cases) nodes words cuts_nodes cuts_words
