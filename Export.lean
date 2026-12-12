import MacauLaw
open MacauLaw MacauLaw.Constitution

def main : IO Unit := do
  for r in book do
    IO.println s!"rule {r.article} {r.premises.length} {r.valid}"
  for t in [0,1,2,3,7,31,32,33,34] do
    for p in [0:t+2] do
      for y in [0:p+2] do
        IO.println s!"votes {t} {p} {y} {quorum77 t p} {passes77 t p y} {repassed51 t p y}"
  for a in [17,18,39,40,41] do
    for y in [0,6,7,14,15,19,20,21] do
      for c in [false,true] do
        for b in [false,true] do
          for d in [false,true] do
            if y ≤ a then
              let p : Person := ⟨if c then .chinese else .portuguese,a,y,b,d,false,false,false⟩
              IO.println s!"person {a} {y} {c} {b} {d} {permanent24 p} {principal63 p} {chief46 p}"
