(* Fixed-memory, direct-mapped table. Each key is the full 64-bit Zobrist key,
   split into immediate 32-bit halves. Hash collisions remain possible; this is
   a tested search cache, not a proof of position identity. *)
let exact = 0
let lower = 1
let upper = 2
let mate = 30000
let mate_threshold = 29000

type t = {
  mask : int;
  capacity : int;
  bytes : int;
  lo : int array;
  hi : int array;
  depth : int array;
  score : int array;
  bound : int array;
  move : int array;
  context : int array;
  age : int array;
  mutable generation : int;
}

let create mb =
  if mb < 1 || mb > 1024 then invalid_arg "Hash must be 1..1024 MB";
  let budget = mb * 1024 * 1024 in
  let slots = ref 1 in
  (* Eight native-int arrays, 64 bytes/slot on the required 64-bit host. Reserve
     1024 bytes for array/record headers so the table stays inside Hash. *)
  while (2 * !slots * 64) + 1024 <= budget do slots := !slots * 2 done;
  let n = !slots in
  { mask = n - 1; capacity = n; bytes = (64 * n) + 1024;
    lo = Array.make n 0; hi = Array.make n 0;
    depth = Array.make n (-1); score = Array.make n 0;
    bound = Array.make n exact; move = Array.make n 0;
    context = Array.make n 0; age = Array.make n 0; generation = 1 }

let clear t =
  Array.fill t.depth 0 t.capacity (-1);
  t.generation <- 1

let index t (p : Position.t) =
  (p.key_lo lxor (p.key_hi lsl 1)) land t.mask

let matches t p i =
  t.depth.(i) >= 0 && t.lo.(i) = p.Position.key_lo
  && t.hi.(i) = p.Position.key_hi

let to_table score ply =
  if score >= mate_threshold then score + ply
  else if score <= -mate_threshold then score - ply else score

let from_table score ply =
  if score >= mate_threshold then score - ply
  else if score <= -mate_threshold then score + ply else score

let score_context (p : Position.t) = p.half = 0 && p.null_floor = 0

let store t p depth score bound move ply =
  let i = index t p in
  if matches t p i || t.age.(i) <> t.generation || depth >= t.depth.(i) then (
    t.lo.(i) <- p.Position.key_lo;
    t.hi.(i) <- p.Position.key_hi;
    t.depth.(i) <- depth;
    t.score.(i) <- to_table score ply;
    t.bound.(i) <- bound;
    t.move.(i) <- move;
    t.context.(i) <- if score_context p then 1 else 0;
    t.age.(i) <- t.generation)

let hashfull t =
  let n = min t.capacity 1000 and used = ref 0 in
  for i = 0 to n - 1 do
    if t.depth.(i) >= 0 && t.age.(i) = t.generation then incr used
  done;
  !used * 1000 / n
