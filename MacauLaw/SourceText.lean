namespace MacauLaw

/-- Byte b is represented by the Unicode scalar 0x100+b so even legacy text,
    NUL and arbitrary PDF streams survive Lean's string literal syntax. -/
structure SourceText where
  sha256 : String
  length : Nat
  chunks : Array String

def SourceText.restore (source : SourceText) : Except String ByteArray := do
  let mut out := ByteArray.emptyWithCapacity source.length
  for chunk in source.chunks do
    for c in chunk do
      let n := c.toNat
      if n < 256 || n ≥ 512 then throw "out-of-alphabet byte"
      out := out.push (n - 256).toUInt8
  if out.size != source.length then throw "length mismatch"
  return out

def exportTexts (docs : Array SourceText) : IO Unit := do
  let stdout ← IO.getStdout
  for doc in docs do
    match doc.restore with
    | .error msg => throw (IO.userError s!"{doc.sha256} {msg}")
    | .ok raw => stdout.write raw
  stdout.flush

#guard (SourceText.restore ⟨"", 2, #["Ā", "ǿ"]⟩).toOption.map (·.data) == some #[0,255]
#guard (SourceText.restore ⟨"", 1, #["a"]⟩).isOk == false
end MacauLaw
