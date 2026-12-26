(* File parsing and validation are confined to the idle UCI thread. *)
let names = [| "pawn"; "knight"; "bishop"; "rook"; "queen"; "mobility"; "tempo"; "flank_advance_mg"; "king_center_eg" |]
let defaults = [| 100; 320; 330; 500; 900; 2; 10; 2; 5 |]
let weights = Array.copy defaults
let version = "skua-genome 1"

let default_text () =
  let buf = Buffer.create 128 in
  Printf.bprintf buf "%s\n" version;
  Array.iteri (fun i name -> Printf.bprintf buf "%s\t%d\n" name defaults.(i)) names;
  Buffer.contents buf

let decimal text =
  let n = String.length text in
  let start = if n > 0 && text.[0] = '-' then 1 else 0 in
  if n = start then invalid_arg "integer";
  for i = start to n - 1 do
    if text.[i] < '0' || text.[i] > '9' then invalid_arg "integer"
  done;
  match int_of_string_opt text with
  | Some v when v >= -10000 && v <= 10000 -> v
  | _ -> invalid_arg "integer range"

let load path =
  let bytes =
    if path = "" || path = "<empty>" then default_text ()
    else In_channel.with_open_bin path (fun ic ->
      let n = In_channel.length ic in
      if n > 65536L then invalid_arg "file too long";
      match In_channel.really_input_string ic (Int64.to_int n) with
      | Some data -> data | None -> invalid_arg "short read")
  in
  let lines = Array.of_list (String.split_on_char '\n' bytes) in
  if lines.(0) <> version then invalid_arg "version";
  let count = Array.length names in
  let len = Array.length lines in
  if len <> count + 1 && not (len = count + 2 && lines.(len-1) = "")
  then invalid_arg "line count";
  let parsed = Array.mapi (fun i name ->
    match String.split_on_char '\t' lines.(i + 1) with
    | [key; text] when key = name -> decimal text
    | _ -> invalid_arg "name or order") names in
  Array.blit parsed 0 weights 0 count;
  Array.blit parsed 0 Evaluation.values 0 5;
  Evaluation.mobility_weight := weights.(5);
  Evaluation.tempo := weights.(6);
  Evaluation.flank_advance_mg := weights.(7);
  Evaluation.king_center_eg := weights.(8);
  Printf.sprintf "info string genome %d %s" count (Digest.to_hex (Digest.string bytes))
