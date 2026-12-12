import MacauLaw
open MacauLaw

def failure {α : Type} (msg : String) : IO α := throw <| IO.userError msg

def requireSome {α : Type} (x : Option α) (msg : String) : IO α :=
  match x with
  | some a => pure a
  | none => failure msg

def checkTree (tokens : List String) : IO Nat := do
  let mut active : List (Nat × Level) := []
  let mut count := 0
  let mut line := 0
  for token in tokens do
    let [kind, label, parent, pos] := token.splitOn ":" | failure s!"bad token {token}"
    let k ← requireSome (Level.parse kind) token
    let p ← requireSome parent.toNat? token
    let n ← requireSome pos.toNat? token
    if label.isEmpty || n ≤ line then failure s!"bad label or line {token}"
    -- Close siblings and lower levels. A parent must still be in scope.
    active := active.dropWhile fun (_, prior) => prior.rank >= k.rank
    match active with
    | [] =>
      if p != 0 || k == .paragraph || k == .item then failure s!"orphan {token}"
    | (idx,prior) :: _ =>
      if p != idx || !prior.permits k then failure s!"bad parent {token}"
    count := count + 1
    active := (count,k) :: active
    line := n
  return count

def values (s : String) := if s == "-" then [] else s.splitOn ","

/-- Independently compute both set differences for every comparison row. -/
def checkPairs : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let [id, kind, cn, pt] := line.trimAsciiEnd.toString.splitOn "\t"
      | failure "bad comparison row"
    let (a,b) := differences (values cn) (values pt)
    if !a.isEmpty || !b.isEmpty then
      IO.println s!"{id}\t{kind}\t{String.intercalate "," a}\t{String.intercalate "," b}"

/-- Reconstruct the mutual pairs of definition positions for each document. -/
def checkDefinitions : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let id :: lang :: tokens := line.trimAsciiEnd.toString.splitOn "\t"
      | failure "bad definition row"
    let mut graph : Graph := []
    for edge in tokens do
      let [a,b] := edge.splitOn ":" | failure "bad edge"
      if a.toNat?.isNone || b.toNat?.isNone || a == b then failure "bad vertex"
      graph := (a,b) :: graph
    for (a,b) in mutualEdges graph do
      if a < b then IO.println s!"{id}\t{lang}\t{a}\t{b}"

def main (args : List String) : IO Unit := do
  if args == ["--pairs"] then return ← checkPairs
  if args == ["--definitions"] then return ← checkDefinitions
  if !args.isEmpty then failure "unknown check"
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
