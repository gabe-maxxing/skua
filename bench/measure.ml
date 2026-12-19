open Engine.Chess
open Runtime_events

(* Single domain. Count the union of minor and major intervals, since
   nested events must not charge the same nanosecond twice. *)
let gc_reader () =
  start ();
  let cursor = create_cursor None in
  let level = ref 0 and since = ref 0L and total = ref 0L in
  let runtime_begin _ time = function
    | EV_MINOR | EV_MAJOR | EV_MAJOR_SLICE ->
        if !level = 0 then since := Timestamp.to_int64 time;
        incr level
    | _ -> ()
  in
  let runtime_end _ time = function
    | EV_MINOR | EV_MAJOR | EV_MAJOR_SLICE ->
        decr level;
        if !level = 0 then
          total := Int64.add !total (Int64.sub (Timestamp.to_int64 time) !since)
    | _ -> ()
  in
  let callbacks =
    Callbacks.create ~runtime_begin ~runtime_end
      ~lost_events:(fun _ _ -> failwith "lost GC events")
      ()
  in
  fun () ->
    ignore (read_poll cursor callbacks None);
    if !level <> 0 then failwith "incomplete GC interval";
    let ns = !total in
    total := 0L;
    ns

let peak_kib () =
  In_channel.with_open_text "/proc/self/status" (fun ic ->
      let rec loop () =
        match In_channel.input_line ic with
        | Some s when String.starts_with ~prefix:"VmHWM:" s ->
            Scanf.sscanf s "VmHWM: %d kB" Fun.id
        | Some _ -> loop ()
        | None -> failwith "missing Linux VmHWM"
      in
      loop ())

let words (s : Gc.stat) = s.minor_words +. s.major_words -. s.promoted_words

let () =
  let layout = Sys.argv.(1) in
  let run =
    match layout with
    | "boxed" -> Default.perft (Default.of_fen Engine.Chess.start)
    | "split" -> Pair.perft (Pair.of_fen Engine.Chess.start)
    | _ -> invalid_arg "boxed or split"
  in
  let read_gc = gc_reader () in
  ignore (run 3);
  for i = 1 to 100 do
    Gc.full_major ();
    ignore (read_gc ());
    let before = words (Gc.quick_stat ()) in
    let t = Unix.gettimeofday () in
    let nodes = run 3 in
    let elapsed = Unix.gettimeofday () -. t in
    let allocated = words (Gc.quick_stat ()) -. before in
    let gc = read_gc () in
    if nodes <> 8902 || elapsed <= 0. then failwith "invalid sample";
    Printf.printf "%s,%d,%d,%.9f,%.3f,%.6f,%Ld,%d\n%!" layout i nodes elapsed
      (float nodes /. elapsed)
      (allocated /. float nodes)
      gc (peak_kib ())
  done
