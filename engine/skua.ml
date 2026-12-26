open Engine

(* UCI and timers run in OCaml system threads; exactly one thread searches.
   Input remains responsive during a search. None of the protocol's strings,
   floats or timer polling lives in Search.negamax/quiescence. *)
let output_lock = Mutex.create ()
let send text =
  Mutex.lock output_lock;
  print_endline text;
  flush stdout;
  Mutex.unlock output_lock

let words s =
  String.map (function '\t' | '\r' | '\n' -> ' ' | c -> c) s
  |> String.trim |> String.split_on_char ' ' |> List.filter (( <> ) "")
let config = Search.default_config ()
let hash_mb = ref 16
let table = ref (Transposition.create !hash_mb)
let position = ref (Position.of_fen Position.start)

type job = { finished : bool Atomic.t; stop : bool Atomic.t; worker : Thread.t }
let active : job option ref = ref None

let stop_job () =
  match !active with
  | None -> ()
  | Some job ->
      Atomic.set job.stop true;
      Thread.join job.worker;
      active := None

let report start (s : Search.t) =
  let elapsed = max 0.000001 (Unix.gettimeofday () -. start) in
  let score =
    if abs s.best_score >= Transposition.mate_threshold then
      let distance = (Transposition.mate - abs s.best_score + 1) / 2 in
      Printf.sprintf "mate %d" (if s.best_score < 0 then -distance else distance)
    else Printf.sprintf "cp %d" s.best_score
  in
  let pv = Buffer.create 256 in
  for i = 0 to s.best_pv_length - 1 do
    if i > 0 then Buffer.add_char pv ' ';
    Buffer.add_string pv (Position.uci s.best_pv.(i))
  done;
  send (Printf.sprintf
          "info depth %d seldepth %d score %s nodes %d nps %d time %d hashfull %d pv %s"
          s.completed_depth s.seldepth score s.nodes
          (int_of_float (float_of_int s.nodes /. elapsed))
          (int_of_float (elapsed *. 1000.)) (Transposition.hashfull s.tt)
          (Buffer.contents pv))

let begin_search depth nodes milliseconds infinite =
  stop_job ();
  let stop = Atomic.make false and finished = Atomic.make false in
  let state = Search.create !position !table config stop in
  let start = Unix.gettimeofday () in
  let worker = Thread.create (fun () ->
      (try
         Search.run state ~depth ~nodes ~on_iteration:(report start);
         (* Even a terminal position must wait for stop in infinite mode. *)
         if infinite then
           while not (Atomic.get stop) do Thread.delay 0.002 done;
         (* A cancelled iteration contributes real visited nodes, but its partial
            score is discarded. Report the last completed score and final count. *)
         report start state;
         send (Printf.sprintf
                 "info string qnodes=%d tt_hits=%d nmp_cuts=%d lmr_searches=%d futility_skips=%d horizon_limits=%d aborted=%b"
                 state.qnodes state.tt_hits state.nmp_cuts state.lmr_searches
                 state.futility_skips state.horizon_limits state.aborted);
         Atomic.set finished true;
         send ("bestmove " ^ (if state.best_move = 0 then "0000"
                              else Position.uci state.best_move))
       with exn ->
         send ("info string fatal search error: " ^ Printexc.to_string exn);
         Atomic.set finished true;
         exit 2);
      Atomic.set finished true) () in
  active := Some { finished; stop; worker };
  if milliseconds > 0 then (
    let deadline = start +. (float_of_int milliseconds /. 1000.) in
    ignore (Thread.create (fun () ->
        while not (Atomic.get finished) && Unix.gettimeofday () < deadline do
          Thread.delay 0.002
        done;
        if not (Atomic.get finished) then Atomic.set stop true) ()))

let bounded_int label low high value =
  match int_of_string_opt value with
  | Some n when n >= low && n <= high -> n
  | _ -> invalid_arg (Printf.sprintf "%s must be %d..%d" label low high)

let boolean value = match String.lowercase_ascii value with
  | "true" | "1" -> true
  | "false" | "0" -> false
  | _ -> invalid_arg "boolean option expects true or false"

let set_option tokens =
  let rec split acc = function
    | "value" :: rest -> (String.concat " " (List.rev acc), String.concat " " rest)
    | x :: rest -> split (x :: acc) rest
    | [] -> (String.concat " " (List.rev acc), "")
  in
  match tokens with
  | "name" :: rest ->
      let name, value = split [] rest in
      if String.lowercase_ascii name = "genomefile" then (
        let error reason = send ("info string genome error " ^ reason); exit 2 in
        (match !active with
         | Some job when not (Atomic.get job.finished) -> error "busy"
         | _ -> stop_job ());
        try
          let identity = Genome.load value in
          Transposition.clear !table;
          send identity
        with Invalid_argument reason -> error reason
           | Sys_error _ -> error "file")
      else (
      stop_job ();
      (match String.lowercase_ascii name with
       | "hash" ->
           let n = bounded_int "Hash" 1 1024 value in
           table := Transposition.create n; hash_mb := n
       | "threads" -> ignore (bounded_int "Threads (single search worker)" 1 1 value)
       | "enablenmp" -> config.nmp <- boolean value; Transposition.clear !table
       | "enablelmr" -> config.lmr <- boolean value; Transposition.clear !table
       | "enablefutility" -> config.futility <- boolean value; Transposition.clear !table
       | "clear hash" -> Transposition.clear !table
       | _ -> ()))
  | _ -> invalid_arg "setoption requires name"

let set_position tokens =
  stop_job ();
  let fen, rest = match tokens with
    | "startpos" :: rest -> (Position.start, rest)
    | "fen" :: a :: b :: c :: d :: e :: f :: rest ->
        (String.concat " " [a; b; c; d; e; f], rest)
    | _ -> invalid_arg "position expects startpos or six-field fen"
  in
  let p = Position.of_fen fen in
  (match rest with
   | [] -> ()
   | "moves" :: moves ->
       List.iter (fun text -> Position.make p (Position.parse_move p text)) moves
   | _ -> invalid_arg "unexpected tokens after position");
  position := p

let go tokens =
  let depth = ref (Search.max_ply - 4) and nodes = ref 0 and movetime = ref 0 in
  let wtime = ref (-1) and btime = ref (-1) and winc = ref 0 and binc = ref 0 in
  let movestogo = ref 30 and infinite = ref false in
  let rec parse = function
    | [] -> ()
    | "depth" :: value :: rest -> depth := bounded_int "depth" 1 (Search.max_ply - 4) value; parse rest
    | "nodes" :: value :: rest -> nodes := bounded_int "nodes" 1 max_int value; parse rest
    | "movetime" :: value :: rest -> movetime := bounded_int "movetime" 1 max_int value; parse rest
    | "wtime" :: value :: rest -> wtime := bounded_int "wtime" 0 max_int value; parse rest
    | "btime" :: value :: rest -> btime := bounded_int "btime" 0 max_int value; parse rest
    | "winc" :: value :: rest -> winc := bounded_int "winc" 0 max_int value; parse rest
    | "binc" :: value :: rest -> binc := bounded_int "binc" 0 max_int value; parse rest
    | "movestogo" :: value :: rest -> movestogo := bounded_int "movestogo" 1 1000 value; parse rest
    | "infinite" :: rest -> infinite := true; parse rest
    | "ponder" :: _ -> invalid_arg "ponder is not supported"
    | "searchmoves" :: _ -> invalid_arg "searchmoves is not supported"
    | [("depth" | "nodes" | "movetime" | "wtime" | "btime" | "winc" | "binc" | "movestogo") as name] ->
        invalid_arg (name ^ " requires a value")
    | _ :: rest -> parse rest
  in
  parse tokens;
  if !movetime = 0 && not !infinite then (
    let remaining = if (!position).side = 0 then !wtime else !btime in
    let increment = if (!position).side = 0 then !winc else !binc in
    if remaining >= 0 then
      movetime := max 1 (min (max 1 (remaining - 20)) ((remaining / !movestogo) + increment / 2)));
  begin_search !depth !nodes !movetime !infinite

let identify () =
  send "id name skua-v1.0";
  send "id author gabe-codex-maxxer";
  send "option name Hash type spin default 16 min 1 max 1024";
  send "option name Threads type spin default 1 min 1 max 1";
  send (Printf.sprintf "option name EnableNMP type check default %b" config.nmp);
  send (Printf.sprintf "option name EnableLMR type check default %b" config.lmr);
  send (Printf.sprintf "option name EnableFutility type check default %b" config.futility);
  send "option name Clear Hash type button";
  send "option name GenomeFile type string default <empty>";
  send "uciok"

let protocol () =
  let running = ref true in
  while !running do
    match input_line stdin with
    | line ->
        (try match words line with
           | ["uci"] -> identify ()
           | ["isready"] -> send "readyok"
           | ["ucinewgame"] -> stop_job (); Transposition.clear !table
           | "setoption" :: args -> set_option args
           | "position" :: args -> set_position args
           | "go" :: args -> go args
           | ["stop"] -> stop_job ()
           | ["quit"] -> stop_job (); running := false
           | ["d"] -> stop_job (); send ("info string fen " ^ Position.fen !position)
           | _ -> ()
         with Invalid_argument message -> send ("info string error " ^ message))
    | exception End_of_file -> stop_job (); running := false
  done

let () =
  let diagnostic_fen = ref Position.start and perft_depth = ref (-1)
  and divide_depth = ref (-1) and legal_fen = ref "" in
  Arg.parse
    [ ("--genome-default", Arg.Unit (fun () -> print_string (Genome.default_text ()); exit 0), "Print built-in weights");
      ("--enable-nmp", Arg.Unit (fun () -> config.nmp <- true), "Enable experimental null-move pruning");
      ("--enable-lmr", Arg.Unit (fun () -> config.lmr <- true), "Enable experimental late-move reductions");
      ("--enable-futility", Arg.Unit (fun () -> config.futility <- true), "Enable experimental futility pruning");
      ("--fen", Arg.Set_string diagnostic_fen, "FEN for diagnostic perft/divide");
      ("--perft", Arg.Set_int perft_depth, "Exhaustive perft depth (no search cuts)");
      ("--divide", Arg.Set_int divide_depth, "Exhaustive divide depth");
      ("--legal", Arg.Set_string legal_fen, "Sorted legal UCI moves for a FEN");
      ("--version", Arg.Unit (fun () -> print_endline "skua-v1.0"; exit 0), "Print version") ]
    (fun _ -> raise (Arg.Bad "unexpected positional argument")) "skua [options]";
  if !legal_fen <> "" then (
    let p = Position.of_fen !legal_fen and moves = Array.make Position.move_capacity 0 in
    let n = Position.generate p moves in
    Array.sub moves 0 n |> Array.map Position.uci |> Array.to_list
    |> List.sort String.compare |> List.iter print_endline)
  else if !perft_depth >= 0 then
    Printf.printf "%d\n" (Position.perft (Position.of_fen !diagnostic_fen) !perft_depth)
  else if !divide_depth >= 1 then (
    let p = Position.of_fen !diagnostic_fen and moves = Array.make Position.move_capacity 0 in
    let n = Position.generate p moves in
    let sorted = Array.sub moves 0 n in
    Array.sort (fun a b -> String.compare (Position.uci a) (Position.uci b)) sorted;
    Array.iter (fun m ->
        Position.make p m;
        let count = Position.perft p (!divide_depth - 1) in
        Position.unmake p;
        Printf.printf "%s %d\n" (Position.uci m) count) sorted)
  else protocol ()
