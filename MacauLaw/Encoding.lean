import MacauLaw.SourceText
/-! Correctness of the code-point offset used by the snapshot producer.
    The digest is metadata. The byte and SHA-256 comparisons are performed
    separately on the actual generated modules. -/
namespace MacauLaw.SourceText

def encodeChar (b : UInt8) : Char := Char.ofNat (256 + b.toNat)

theorem encodeNat (b : UInt8) : (encodeChar b).toNat = 256 + b.toNat := by
  have bound := b.toNat_lt
  have valid : Nat.isValidChar (256 + b.toNat) := Or.inl (by omega)
  unfold encodeChar Char.ofNat
  simp only [valid, ↓reduceDIte]
  rfl

def encodeChunk (bs : List UInt8) := String.ofList (bs.map encodeChar)

private theorem upper (a : UInt8) : ¬ 512 ≤ 256 + a.toNat := by
  have h := a.toNat_lt
  omega

private theorem lower (a : UInt8) : ¬ 256 + a.toNat < 256 := by omega

private theorem gather (bs : List UInt8) (init : ByteArray) :
    bs.foldl (fun state b => state.push b) init = ⟨init.data ++ bs.toArray⟩ := by
  induction bs generalizing init with
  | nil => simp
  | cons b rest ih =>
    rw [List.foldl_cons, ih, ByteArray.data_push, Array.push_eq_append, Array.append_assoc]
    rw [List.toArray_cons b rest]

private theorem gatherChunks (xs : List (List UInt8)) (init : ByteArray) :
    xs.foldl (fun state bs => ⟨state.data ++ bs.toArray⟩) init =
      ⟨init.data ++ xs.flatten.toArray⟩ := by
  induction xs generalizing init with
  | nil => simp
  | cons b rest ih =>
    simp [ih, List.flatten_cons, Array.append_assoc]

def encode (digest : String) (chunks : List (List UInt8)) : SourceText :=
  ⟨digest, chunks.flatten.length, (chunks.map encodeChunk).toArray⟩

theorem restoreWithLength (digest : String) (chunks : List (List UInt8)) (n : Nat) :
    ({ encode digest chunks with length := n }).restore =
      if chunks.flatten.length = n then .ok ⟨chunks.flatten.toArray⟩ else .error "length mismatch" := by
  simp only [SourceText.restore, encode, ← Array.forIn_toList,
    String.forIn_eq_forIn_toList, List.forIn_map, encodeChunk, String.toList_ofList]
  simp [encodeNat, upper, lower, gather]
  rw [gatherChunks]
  have empty (n : Nat) : (ByteArray.emptyWithCapacity n).data = #[] := rfl
  have size (data : Array UInt8) : (ByteArray.mk data).size = data.size := rfl
  simp [empty, size]
  split <;> rfl

/-- Reconstruct any list of byte sequences, even empty files or empty chunks. -/
theorem restore_encode (digest : String) (chunks : List (List UInt8)) :
    (encode digest chunks).restore = .ok ⟨chunks.flatten.toArray⟩ := by
  simpa [encode] using restoreWithLength digest chunks chunks.flatten.length

/-- A declared length different from the number of encoded bytes is rejected. -/
theorem wrongLength (digest : String) (chunks : List (List UInt8)) (n : Nat)
    (h : chunks.flatten.length ≠ n) :
    ({ encode digest chunks with length := n }).restore = .error "length mismatch" := by
  rw [restoreWithLength]
  simp only [h, ↓reduceIte]

end MacauLaw.SourceText
