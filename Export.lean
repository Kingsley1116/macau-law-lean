import MacauLaw
open MacauLaw MacauLaw.Constitution
open MacauLaw.MinimumWage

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
  for ym in [202010,202011,202101,202312,202401,202402,202403,202512,202601,202602,202603,202612,202613,202701] do
    let s := (schedule ym).getD ⟨0,0,0,0⟩
    IO.println s!"schedule {ym} {s.monthly} {s.weekly} {s.daily} {s.hourly}"
    for a in [Month.mk 5760 160, ⟨2960,80⟩, ⟨0,0⟩] do
      for b in [Month.mk 5760 160, ⟨2960,80⟩] do
        for c in [Month.mk 2560 80, ⟨5120,160⟩, ⟨5600,160⟩, ⟨2799,80⟩, ⟨2800,80⟩, ⟨0,0⟩] do
          let res := match assess ym a b c with
            | .month => "month"
            | .three => "three"
            | .below => "below"
            | .review => "review"
          let alternative := s.hourly > 0 && equalWeights s.hourly a b c
          IO.println s!"wage {ym} {a.pay} {a.hours} {b.pay} {b.hours} {c.pay} {c.hours} {res} {alternative}"
