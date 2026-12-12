namespace MacauLaw
abbrev Graph := List (String × String)

def mutualEdges (g : Graph) : Graph :=
  g.filter fun (a,b) => a != b && g.contains (b,a)

theorem reverseExists (g : Graph) (a b : String) (h : (a,b) ∈ mutualEdges g) :
    (b,a) ∈ g := by
  simp [mutualEdges] at h
  exact h.2.2

end MacauLaw
