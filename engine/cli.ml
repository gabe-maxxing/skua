open Engine.Chess
open Default

let run () =
  match Array.to_list Sys.argv with
  | [ _; "legal"; s ] ->
      List.iter (fun m -> print_endline (uci m)) (moves (of_fen s))
  | [ _; (("perft" | "divide") as cmd); d ]
  | [ _; (("perft" | "divide") as cmd); d; _ ] ->
      let pos =
        of_fen (if Array.length Sys.argv = 4 then Sys.argv.(3) else start)
      in
      let depth = int_of_string d in
      if cmd = "perft" then Printf.printf "%d\n" (perft pos depth)
      else
        List.iter
          (fun (move, n) -> Printf.printf "%s %d\n" move n)
          (divide pos depth)
  | _ -> invalid_arg "usage: cli legal FEN | (perft|divide) DEPTH [FEN]"

let () =
  try run ()
  with Invalid_argument msg | Failure msg ->
    prerr_endline msg;
    exit 2
