import MacauLaw
open MacauLaw

def failure {α : Type} (msg : String) : IO α := throw <| IO.userError msg

def requireSome {α : Type} (x : Option α) (msg : String) : IO α :=
  match x with
  | some a => pure a
  | none => failure msg

def checkTree (tokens : List String) : IO Nat := do
  let mut levels : Array Level := #[]
  let mut line := 0
  for token in tokens do
    let [kind, label, parent, pos] := token.splitOn ":" | failure s!"bad token {token}"
    let k ← requireSome (Level.parse kind) token
    let p ← requireSome parent.toNat? token
    let n ← requireSome pos.toNat? token
    if label.isEmpty || n ≤ line then failure s!"bad label or line {token}"
    if p == 0 then
      if k == .paragraph || k == .item then failure s!"orphan {token}"
    else
      let prior ← requireSome levels[p-1]? token
      if !prior.permits k then failure s!"bad parent {token}"
    levels := levels.push k
    line := n
  return levels.size

def main : IO Unit := do
  let stdin ← IO.getStdin
  let mut ids : Std.HashSet String := {}
  let mut structureCount := 0
  let mut copies := 0
  repeat
    let s ← stdin.getLine
    if s.isEmpty then break
    let id :: lang :: state :: bytes :: sha :: nodes := s.trimAsciiEnd.toString.splitOn "\t"
      | failure "missing edition fields"
    let key := id ++ ":" ++ lang
    if ids.contains key then failure s!"duplicate {key}"
    ids := ids.insert key
    let n ← requireSome bytes.toNat? key
    let l ← requireSome (Language.parse lang) key
    if !["stored","unresolved","ambiguous","unavailable","unlinked"].contains state then failure key
    let edition : Edition := ⟨id, l, state == "stored", n, if sha == "-" then "" else sha⟩
    if !edition.valid then failure s!"invalid edition {key}"
    if edition.available then copies := copies + 1
    else if !nodes.isEmpty then failure s!"structure without text {key}"
    try structureCount := structureCount + (← checkTree nodes)
    catch e => failure s!"{key} {e}"
  if ids.isEmpty then failure "empty catalogue"
  IO.println s!"{ids.size} {copies} {structureCount}"
