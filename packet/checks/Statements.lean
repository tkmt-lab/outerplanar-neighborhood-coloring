/-! Finite simple graphs on a labelled vertex set. Any finite graph can be
labelled in this way. The four final definitions are propositions. -/
namespace Neighbourhood

structure Graph (n : Nat) where
  adj : Fin n → Fin n → Prop
  symm : ∀ u v, adj u v → adj v u
  loopless : ∀ v, ¬ adj v v

def NoIsolates (G : Graph n) : Prop := ∀ v, ∃ u, G.adj v u

/-- A numbering on the circle. Injectivity makes it a permutation of Fin n. -/
def Numbering (pos : Fin n → Fin n) : Prop :=
  ∀ u v, pos u = pos v → u = v

/-- Straight chords between vertices in this circular order have no crossing. -/
def Outerplanar (G : Graph n) : Prop :=
  ∃ pos : Fin n → Fin n, Numbering pos ∧
    ∀ a b c d, pos a < pos b → pos b < pos c → pos c < pos d →
      G.adj a c → ¬ G.adj b d

/-- A chordal completion with a perfect elimination ordering in which each
vertex has at most two later neighbours (the elimination criterion for width ≤ 2). -/
def WidthAtMostTwo (G : Graph n) : Prop :=
  ∃ (H : Graph n) (pos : Fin n → Fin n), Numbering pos ∧
    (∀ u v, G.adj u v → H.adj u v) ∧
    (∀ v a b, H.adj v a → pos v < pos a → H.adj v b → pos v < pos b →
      a ≠ b → H.adj a b) ∧
    (∀ v a b c, H.adj v a → pos v < pos a → H.adj v b → pos v < pos b →
      H.adj v c → pos v < pos c → a = b ∨ a = c ∨ b = c)

abbrev Region (n : Nat) := Fin n → Prop

def ConflictFree (colour : Fin n → Fin k) (region : Region n) : Prop :=
  ∃ w, region w ∧ ∀ u, region u → colour u = colour w → u = w

def UniqueMaximum (colour : Fin n → Fin k) (region : Region n) : Prop :=
  ∃ w, region w ∧ ∀ u, region u → u ≠ w → colour u < colour w

def OpenCF (G : Graph n) (k : Nat) : Prop :=
  ∃ colour : Fin n → Fin k, ∀ v, ConflictFree colour (G.adj v)

def OpenUM (G : Graph n) (k : Nat) : Prop :=
  ∃ colour : Fin n → Fin k, ∀ v, UniqueMaximum colour (G.adj v)

def ClosedUM (G : Graph n) (k : Nat) : Prop :=
  ∃ colour : Fin n → Fin k, ∀ v, UniqueMaximum colour (fun u => u = v ∨ G.adj v u)

abbrev Family := (n : Nat) → Graph n → Prop
abbrev Colourability := (n : Nat) → Graph n → Nat → Prop

/-- Every member admits k colours. Some member fails with one fewer colour.
Smaller palettes embed order-preservingly into larger ones. -/
def Sharp (family : Family) (admits : Colourability) (k : Nat) : Prop :=
  (∀ n G, family n G → admits n G k) ∧
  (∃ n G, family n G ∧ ¬ admits n G (k - 1))

def statementE : Prop :=
  Sharp (fun _ G => Outerplanar G ∧ NoIsolates G) (fun _ => OpenCF) 3

def statementFOuter : Prop :=
  Sharp (fun _ G => Outerplanar G ∧ NoIsolates G) (fun _ => OpenUM) 4

def statementFWidthTwo : Prop :=
  Sharp (fun _ G => WidthAtMostTwo G ∧ NoIsolates G) (fun _ => OpenUM) 4

def statementG : Prop :=
  Sharp (fun _ G => Outerplanar G) (fun _ => ClosedUM) 3

end Neighbourhood
