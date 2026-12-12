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
    if k == .rangeNote && (RangeNote.parse? label).isNone then failure s!"invalid range {token}"
    if k == .article && label.contains '.' then failure s!"invalid article {token}"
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

def passageLabels (tokens : String) : IO (List String) := do
  let mut previous := 0
  let mut labels := []
  for token in tokens.splitOn "," do
    let [block, label] := token.splitOn ":" | failure "bad passage target"
    let n ← requireSome block.toNat? token
    if n == 0 || n < previous || label.isEmpty then failure token
    labels := label :: labels
    previous := n
  return labels.reverse

def checkPassages : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let [id, article, cn, pt] := line.trimAsciiEnd.toString.splitOn "\t"
      | failure "bad passage"
    let left ← passageLabels cn
    let right ← passageLabels pt
    if left.length != right.length then failure "incomparable passages"
    if let some (a,b) := Paired.substitution left right then
      IO.println s!"{id}\t{article}\t{a}\t{b}"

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

/-- Read the checked trees, then follow every explicit local and Basic Law
    article reference. The first annex ends the host numbering space. -/
def checkAddresses : IO Unit := do
  let stdin ← IO.getStdin
  let mut indexes : Std.HashMap String AddressIndex := {}
  repeat
    let line ← stdin.getLine
    if line.isEmpty then failure "missing reference stream"
    if line == "--references\n" then break
    let id :: lang :: _ :: _ :: _ :: tokens := line.trimAsciiEnd.toString.splitOn "\t"
      | failure "bad edition for article index"
    let mut index : AddressIndex := []
    for token in tokens do
      let [kind, label, _, pos] := token.splitOn ":" | failure "bad structure node"
      if kind == "X" then break
      if kind == "A" || kind == "R" then
        if kind == "R" && (RangeNote.parse? label).isNone then failure "bad range"
        if kind == "A" && label.contains '.' then failure "bad article label"
        let n ← requireSome pos.toNat? token
        index := (label,n) :: index
    if !index.isEmpty then indexes := indexes.insert (id ++ ":" ++ lang) index.reverse
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let [id, lang, pos, scope, label] := line.trimAsciiEnd.toString.splitOn "\t"
      | failure "bad article reference"
    if scope != "self" && scope != "BL" then failure "bad reference scope"
    let dest := if scope == "BL" then "BL" else id
    let candidates := indexes.getD (dest ++ ":" ++ lang) []
    let hits := printedPositions candidates label
    let blocks := if hits.isEmpty then "-" else String.intercalate "," (hits.map toString)
    let state ← match structuralResolution hits with
      | .outside => pure "outside"
      | .uncertain => pure "uncertain"
      | .ambiguous => pure "ambiguous"
      | _ => failure "structural lookup cannot infer legal effect"
    IO.println s!"{id}\t{lang}\t{pos}\t{scope}\t{label}\t{dest}\t{blocks}\t{state}"

/-- Recompute exact sums and unequal line counts from the ordered rows. -/
def checkInstalments : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let id :: tokens := line.trimAsciiEnd.toString.splitOn "\t" | failure "bad instalment input"
    if id.isEmpty || tokens.length < 3 then failure "incomplete schedule"
    let mut cnPos := 0
    let mut ptPos := 0
    let mut amounts : List Instalments.Amounts := []
    for token in tokens do
      let [y,i,a,j,b] := token.splitOn ":" | failure "invalid amount"
      let year ← requireSome y.toNat? token
      let left ← requireSome i.toNat? token
      let right ← requireSome j.toNat? token
      if left ≤ cnPos || right ≤ ptPos then failure "unordered amounts"
      if amounts.isEmpty then
        if year != 0 then failure "missing total"
      else if year < 1900 || year > 2099 then failure "invalid instalment year"
      cnPos := left
      ptPos := right
      amounts := ⟨← requireSome a.toNat? token, ← requireSome b.toNat? token⟩ :: amounts
    let declared :: parts := amounts.reverse | failure "missing amounts"
    let sums := Instalments.totals parts
    IO.println s!"{id}\t{parts.length}\t{declared.cn}\t{declared.pt}\t{sums.cn}\t{sums.pt}\t{Instalments.differences parts}"

/-- Compare the two numbered annexes with the catalogue and enforce the
    printed sequence and block order independently in each language. -/
def checkConfirmations : IO Unit := do
  let stdin ← IO.getStdin
  let mut previous := ""
  let mut seen : List String := []
  let mut lastNumber := 0
  let mut lastCN := 0
  let mut lastPT := 0
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let [law, annex, seq, i, cn, d, j, pt, e, target, left, right, stamp] :=
        line.trimAsciiEnd.toString.splitOn "\t" | failure "bad confirmation row"
    if law.isEmpty || annex.isEmpty then failure "missing law or annex"
    if law != previous then
      if seen.contains law then failure "repeated law group"
      seen := law :: seen
      previous := law
      lastNumber := 0
      lastCN := 0
      lastPT := 0
    let n ← requireSome seq.toNat? seq
    let cnPos ← requireSome i.toNat? i
    let ptPos ← requireSome j.toNat? j
    if n != lastNumber + 1 || cnPos ≤ lastCN || ptPos ≤ lastPT then
      failure "broken confirmation sequence"
    lastNumber := n
    lastCN := cnPos
    lastPT := ptPos
    let mut pair : Option (Confirmations.Reference × Confirmations.Reference) := none
    if target != "-" then
      let day ← requireSome stamp.toNat? stamp
      pair := some (⟨left, day⟩, ⟨right, day⟩)
    else if left != "-" || right != "-" || stamp != "-" then
      failure "unexpected catalogue fields"
    let result := Confirmations.compareRow ⟨cn, ← requireSome d.toNat? d⟩
      ⟨pt, ← requireSome e.toNat? e⟩ pair
    let tag := match result with
      | .serial => "serial"
      | .date => "date"
      | .missing => "missing"
      | .catalogueSerial => "catalogue-serial"
      | .catalogueDate => "catalogue-date"
      | .aligned => "aligned"
    IO.println s!"{law}\t{seq}\t{target}\t{tag}"

/-- Dates are supplied as calendar day ordinals. Only compare the printed bounds. -/
def checkPeriods : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let [key, start, finish, day] := line.trimAsciiEnd.toString.splitOn "\t"
      | failure "bad period row"
    let a ← requireSome start.toNat? start
    let b ← requireSome finish.toNat? finish
    let d ← requireSome day.toNat? day
    if a == 0 || d == 0 || b < a then failure "invalid date interval"
    let tag ← match (labelledPeriod a b).atDate d with
      | .active => pure "inside"
      | .ended => pure "after"
      | .pending => pure "before"
      | _ => failure "unexpected result for explicit period"
    IO.println s!"{key}\t{day}\t{tag}"

def main (args : List String) : IO Unit := do
  if args == ["--periods"] then return ← checkPeriods
  if args == ["--confirmations"] then return ← checkConfirmations
  if args == ["--instalments"] then return ← checkInstalments
  if args == ["--passages"] then return ← checkPassages
  if args == ["--addresses"] then return ← checkAddresses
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
