(* Knuth and Moore, An Analysis of Alpha-Beta Pruning (1975).
   Count paths in two idealised bound trees. Walk ALL children and assign
   no chess scores. Assume that the first child is optimal at every node. *)
type counts = { leaves : int; one : int; all : int }

let leaf = { leaves = 1; one = 1; all = 1 }

let branch children =
  match children with
  | [] -> failwith "fixture ends before depth limit"
  | first :: _ ->
      (* Roles swap at each ply. A side restricted to its first move permits
         every reply. A side free to choose restricts each reply to the first. *)
      let sum f = List.fold_left (fun n child -> n + f child) 0 children in
      {
        leaves = sum (fun c -> c.leaves);
        one = first.all;
        all = sum (fun c -> c.one);
      }

(* The two path sets share precisely the path taking the first move at every ply. *)
let union c = c.one + c.all - 1

let rec regular = function
  | [] -> leaf
  | width :: rest -> branch (List.init width (fun _ -> regular rest))

let rec pow b d = if d = 0 then 1 else b * pow b (d - 1)

let check widths expected =
  let c = regular widths in
  if c.leaves <> List.fold_left ( * ) 1 widths || union c <> expected then
    failwith "bad leaf count";
  Printf.printf "%s: %d of %d\n"
    (String.concat "x" (List.map string_of_int widths))
    (union c) c.leaves

(* Compare the existing generator order with its reversal at every node.
   Return summaries for both orders in one traversal. *)
let rec inspect pos depth =
  if depth = 0 then (leaf, leaf)
  else
    let forward = ref [] and backward = ref [] in
    Engine.Chess.Default.iter pos (fun _ child ->
        let f, b = inspect child (depth - 1) in
        forward := f :: !forward;
        backward := b :: !backward);
    (branch (List.rev !forward), branch !backward)

let () =
  check [ 4; 3; 1 ] 6;
  check [ 4; 1; 3 ] 12;
  for depth = 1 to 5 do
    check
      (List.init depth (fun _ -> 4))
      (pow 4 ((depth + 1) / 2) + pow 4 (depth / 2) - 1)
  done;
  In_channel.with_open_text Sys.argv.(1) (fun input ->
      List.iteri
        (fun i expected ->
          let pos = Engine.Chess.Default.of_fen (input_line input) in
          let f, b = inspect pos 3 in
          if f.leaves <> expected || b.leaves <> expected then
            failwith "wrong depth-3 leaf count";
          Printf.printf
            "Line %d: total %d, forward union %d, reversed union %d\n" (i + 1)
            f.leaves (union f) (union b))
        [ 8902; 97862; 2812; 9467; 9467 ])
