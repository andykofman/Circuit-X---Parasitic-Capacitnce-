* Two-strip model, 1 mm length
.subckt pair a b ref
Ccouple a b 4.9719457082e-14
Cleft a ref 8.5580154878e-14
Cright b ref 8.5580154878e-14
.ends
Xlines left right 0 pair
Rleft left 0 1000
Rright right 0 1000
