import Lean

/-! Finite verification of the open-neighborhood four-color certificate. -/
namespace OpenUM
open Lean

structure Row where
  a : Nat
  b : Nat
  x : Nat
  y : Nat
  deriving BEq, Hashable, Repr, Inhabited

structure State where
  edge : Bool
  linked : Bool
  rows : List Row
  deriving Inhabited

inductive Key where
  | seed (edge : Bool)
  | series (left right : Nat)
  | parallel (left right : Nat)
  deriving BEq, Hashable, Repr, Inhabited

structure RepInput where
  id : Nat
  n : Nat
  edges : List (List Nat)
  edge : Bool
  linked : Bool
  rows : List (List Nat)
  deriving FromJson

structure Table where
  k : Nat
  mode : String
  representatives : List RepInput
  transitions : List (List Json)
  deriving FromJson

structure Packet where
  table : Table
  dag : List (List Json)
  deriving FromJson

abbrev Result := Except String
abbrev Ticket := Key × Nat

def readTicket : List Json → Result Ticket
  | [.str "seed", bit, target] => do
    let e ← bit.getNat?
    if e > 1 then throw "seed bit"
    return (.seed (e == 1), ← target.getNat?)
  | [.str "parallel", l, r, target] => do
    return (.parallel (← l.getNat?) (← r.getNat?), ← target.getNat?)
  | [.str "series", l, r, target] => do
    return (.series (← l.getNat?) (← r.getNat?), ← target.getNat?)
  | _ => throw "invalid seed or binary record"

def singleton (c : Nat) := 2 * c - 1

/-- Capped maximum of the union of two multisets of colors. -/
def mix (s t : Nat) : Nat :=
  if s == 0 then t else if t == 0 then s else
  let m := (s + 1) / 2
  let n := (t + 1) / 2
  if m == n then 2 * m else max s t

def withEdge (e : Bool) (s c : Nat) : Nat :=
  if e then mix s (singleton c) else s

def uniqueMax (s : Nat) : Bool := s % 2 == 1

def colors := [1, 2, 3, 4]

def seed (e : Bool) : State :=
  ⟨e, e, colors.flatMap fun a => colors.map fun b => ⟨a,b,0,0⟩⟩

def parallelState (l r : State) : State := Id.run do
  let mut found : Std.HashSet Row := {}
  for i in l.rows do
    for j in r.rows do
      if i.a == j.a && i.b == j.b then
        found := found.insert ⟨i.a, i.b, mix i.x j.x, mix i.y j.y⟩
  return ⟨l.edge || r.edge, l.linked || r.linked, found.toList⟩

def seriesState (l r : State) : State := Id.run do
  let mut found : Std.HashSet Row := {}
  for i in l.rows do
    for j in r.rows do
      if i.b == j.a then
        let left := withEdge l.edge i.y i.a
        let right := withEdge r.edge j.x j.b
        if uniqueMax (mix left right) then
          found := found.insert ⟨i.a, j.b, withEdge l.edge i.x i.b, withEdge r.edge j.y j.a⟩
  return ⟨false, l.linked && r.linked, found.toList⟩

abbrev Edge := Nat × Nat

structure Graph where
  n : Nat
  edges : List Edge
  deriving Inhabited

def ordered (a b : Nat) : Edge := (min a b, max a b)

def rename (es : List Edge) (f : Nat → Nat) := es.map fun (i,j) => ordered (f i) (f j)

def seedGraph (e : Bool) : Graph := ⟨2, if e then [(0,1)] else []⟩

def parallelGraph (l r : Graph) : Graph :=
  let rs := rename r.edges fun i => if i < 2 then i else i + l.n - 2
  ⟨l.n + r.n - 2, (l.edges ++ rs).eraseDups⟩

def seriesGraph (l r : Graph) : Graph :=
  let ls := rename l.edges fun i => if i == 0 then 0 else i + 1
  let rs := rename r.edges fun i => if i == 0 then 2 else if i == 1 then 1 else i + l.n - 1
  ⟨l.n + r.n - 1, ls ++ rs⟩

def adjacent (g : Graph) (i j : Nat) := g.edges.contains (ordered i j)

def degree (g : Graph) (v : Nat) := g.edges.countP fun e => e.1 == v || e.2 == v

/-- Flood fill for at most n rounds in the supplied simple graph. -/
def reachable (g : Graph) (root : Nat) : Std.HashSet Nat := Id.run do
  let mut reached := ({} : Std.HashSet Nat).insert root
  for _ in [:g.n] do
    let before := reached.size
    for (a,b) in g.edges do
      if reached.contains a || reached.contains b then
        reached := (reached.insert a).insert b
    if reached.size == before then break
  return reached

/-- Extend an injective partial adjacency-preserving map with fixed boundary. -/
def extendIso (g h : Graph) (mapped : List Edge) (unused : List Nat) : List Nat → Bool
  | [] => true
  | i :: is => unused.any fun j =>
    degree g i == degree h j &&
    mapped.all (fun (a,b) => adjacent g i a == adjacent h j b) &&
    extendIso g h ((i,j)::mapped) (unused.erase j) is

def sameGraph (g h : Graph) : Bool :=
  g.n == h.n && g.edges.length == h.edges.length &&
    (g.edges.all h.edges.contains ||
      (adjacent g 0 1 == adjacent h 0 1 &&
        let internal := (List.range g.n).drop 2
        extendIso g h [(0,0),(1,1)] internal internal))

structure Node where
  g : Graph
  s : State
  deriving Inhabited

abbrev Nodes := Std.HashMap Nat Node

def ready (known : Nodes) : Key → Bool
  | .seed _ => true
  | .parallel l r | .series l r => known.contains l && known.contains r

/-- Only called for ready nodes. Each occurrence gets fresh internal vertices. -/
def makeNode (known : Nodes) : Key → Result Node
  | .seed e => return ⟨seedGraph e, seed e⟩
  | .parallel i j => do
    let l := known[i]!
    let r := known[j]!
    return ⟨parallelGraph l.g r.g, parallelState l.s r.s⟩
  | .series i j => do
    let l := known[i]!
    let r := known[j]!
    unless l.s.linked || r.s.linked do throw "illegal series in DAG"
    return ⟨seriesGraph l.g r.g, seriesState l.s r.s⟩

def buildDag (todo : List Ticket) (known : Nodes) : Nat → Result Nodes
  | 0 => if todo.isEmpty then .ok known else .error "unfinished DAG"
  | fuel + 1 => do
    if todo.isEmpty then return known
    let (batch, waiting) := todo.partition fun t => ready known t.1
    if batch.isEmpty then throw "cycle or missing operand in DAG"
    let mut next := known
    for (key, id) in batch do
      if next.contains id then throw s!"duplicate DAG id {id}"
      next := next.insert id (← makeNode known key)
    buildDag waiting next fuel

def checkRep (nodes : Nodes) (r : RepInput) : Result State := do
  let some node := nodes[r.id]? | throw s!"missing DAG representative {r.id}"
  let es ← r.edges.mapM fun
    | [a,b] => do
      unless a < r.n && b < r.n && a != b do throw s!"invalid edge at {r.id}"
      pure (ordered a b)
    | _ => throw "edge arity"
  unless es.eraseDups.length == es.length && sameGraph node.g ⟨r.n, es⟩ do
    throw s!"graph realization at {r.id}"
  unless r.edge == node.s.edge && r.linked == node.s.linked do throw s!"flags at {r.id}"
  let graph := Graph.mk r.n es
  let side := reachable graph 0
  let other := reachable graph 1
  unless r.edge == adjacent graph 0 1 && r.linked == side.contains 1 &&
      (List.range r.n).all (fun i => side.contains i || other.contains i) do
    throw s!"graph boundary at {r.id}"
  let rows ← r.rows.mapM fun
    | [a,b,x,y] => pure (Row.mk a b x y)
    | _ => throw "row arity"
  let expected := Std.HashSet.ofList node.s.rows
  let supplied := Std.HashSet.ofList rows
  unless supplied.size == rows.length && supplied.size == expected.size &&
      rows.all expected.contains do throw s!"rows at {r.id}"
  return node.s

/-- Bit (9*u+v) corresponds to external signals (u,v) for fixed terminal colors. -/
def rectangle (x y : Nat) : Nat := Id.run do
  let mut bits := 0
  for u in [:9] do
    for v in [:9] do
      if uniqueMax (mix x u) && uniqueMax (mix y v) then
        bits := bits ||| (1 <<< (9*u + v))
  return bits

def rectangles : Array Nat := (Array.range 81).map fun i => rectangle (i / 9) (i % 9)

def acceptMasks (s : State) : Array Nat := Id.run do
  let mut masks := Array.replicate 16 0
  for row in s.rows do
    let x := withEdge s.edge row.x row.b
    let y := withEdge s.edge row.y row.a
    let rect := rectangles[9*x+y]!
    let i := 4*(row.a-1) + row.b-1
    masks := masks.modify i (· ||| rect)
  return masks

structure Summary where
  state : State
  masks : Array Nat
  deriving Inhabited

abbrev Reps := Std.HashMap Nat Summary

def obligations (ids : List Nat) (reps : Reps) : List Key := Id.run do
  let mut keys := [.seed false, .seed true]
  for l in ids do
    for r in ids do
      keys := .parallel l r :: keys
      if reps[l]!.state.linked || reps[r]!.state.linked then
        keys := .series l r :: keys
  return keys.reverse

def productState (reps : Reps) : Key → State
  | .seed e => seed e
  | .parallel l r => parallelState reps[l]!.state reps[r]!.state
  | .series l r => seriesState reps[l]!.state reps[r]!.state

/-- Success of this total finite computation defines the certificate predicate. -/
def check (p : Packet) : Result String := do
  unless p.table.k == 4 && p.table.mode == "open-um" do throw "expected k=4, mode=open-um"
  let dag ← p.dag.mapM readTicket
  let nodes ← buildDag dag {} dag.length
  let ids := p.table.representatives.map (·.id)
  let mut reps : Reps := {}
  let mut rowCount := 0
  for r in p.table.representatives do
    if reps.contains r.id then throw s!"duplicate representative {r.id}"
    let s ← checkRep nodes r
    reps := reps.insert r.id ⟨s, acceptMasks s⟩
    rowCount := rowCount + s.rows.length
  let mut supplied : Std.HashMap Key Nat := {}
  for record in p.table.transitions do
    let (key, dst) ← readTicket record
    if supplied.contains key then throw s!"duplicate transition {repr key}"
    supplied := supplied.insert key dst
  let keys := obligations ids reps
  for key in keys do
    let some dst := supplied[key]? | throw s!"missing transition {repr key}"
    let some target := reps[dst]? | throw s!"unknown target {dst}"
    let s := productState reps key
    unless s.edge == target.state.edge && s.linked == target.state.linked do
      throw s!"class at {repr key} -> {dst}"
    let actual := acceptMasks s
    for i in [:16] do
      let needed := target.masks[i]!
      unless (needed &&& actual[i]!) == needed do
        let missing := needed ^^^ (needed &&& actual[i]!)
        let some bit := (List.range 81).find? (fun j => missing.testBit j)
          | throw "unlocated coverage difference"
        throw s!"coverage at {repr key} -> {dst}, colors ({i / 4 + 1},{i % 4 + 1}), external ({bit / 9},{bit % 9})"
  unless supplied.size == keys.length do throw "extra transition outside legal domain"
  let mut finals : List Nat := []
  for id in ids do
    let r := reps[id]!
    if r.state.linked then
      unless r.masks.any (fun m => (m &&& 1) == 1) do throw s!"final at {id}"
      finals := id :: finals
  return s!"PASS k=4 dag={nodes.size} reps={ids.length} rows={rowCount} keys={keys.length} finals={finals.reverse}"

def checkText (input : String) : Result String := do
  let json ← Json.parse input
  check (← fromJson? json)

def acceptsText (input : String) : Bool :=
  match checkText input with
  | .ok _ => true
  | .error _ => false

/-- Tiny positive controls with closed-form answers for a repeated edge and a path. -/
def small : Bool := Id.run do
  let e := seed true
  let doubled := parallelState e e
  let path := seriesState e e
  let wanted : List Row := colors.flatMap fun a => colors.flatMap fun b =>
    if a == b then [] else colors.map fun c => ⟨a,b,singleton c,singleton c⟩
  let expected := Std.HashSet.ofList wanted
  let pm := acceptMasks path
  return sameGraph (parallelGraph (seedGraph true) (seedGraph true)) (seedGraph true) &&
    doubled.edge && doubled.linked && doubled.rows.length == 16 &&
    doubled.rows.all (seed true).rows.contains && (acceptMasks doubled).all (fun m => m % 2 == 1) &&
    !path.edge && path.linked && path.rows.length == expected.size && path.rows.all expected.contains &&
    (List.range 16).all (fun i => (pm[i]! % 2 == 1) == (i / 4 != i % 4))

end OpenUM

def main (args : List String) : IO UInt32 := do
  match args with
  | ["--small"] =>
    if OpenUM.small then
      IO.println "PASS small: doubled edge and three-vertex path"
      return 0
    IO.eprintln "FAIL small"
    return 1
  | [path] =>
    match OpenUM.checkText (← IO.FS.readFile path) with
    | .ok msg => IO.println msg; return 0
    | .error msg => IO.eprintln s!"FAIL {msg}"; return 1
  | _ => IO.eprintln "usage: lean --run Check.lean PACKET.json | --small"; return 2
