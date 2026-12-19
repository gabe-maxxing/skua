module type S = sig
  type t

  val empty : t
  val has : t -> int -> bool
  val toggle : t -> int -> t
end

(* A1 is bit zero. H8 occupies the sign bit in the boxed representation. *)
module Boxed : S = struct
  type t = int64

  let empty = 0L
  let mask i = Int64.shift_left 1L i
  let has b i = Int64.logand b (mask i) <> 0L
  let toggle b i = Int64.logxor b (mask i)
end

module Split : S = struct
  type t = int * int

  let () = if Sys.int_size <> 63 then failwith "requires 63-bit ints"
  let empty = (0, 0)

  (* Bit 62 may make lo negative. Only bitwise operations inspect it. *)
  let has (lo, hi) i = if i = 63 then hi <> 0 else lo land (1 lsl i) <> 0

  let toggle (lo, hi) i =
    if i = 63 then (lo, hi lxor 1) else (lo lxor (1 lsl i), hi)
end
