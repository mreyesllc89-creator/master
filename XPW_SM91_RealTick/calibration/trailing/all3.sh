D=../data; C=./cal3
$C $D/xau_train.bin 4 m < wide_xau.txt > wide_xau.out; echo "wide xau $(date)"
for m in xau btc; do for k in tight dollar; do $C $D/${m}_apr_sep.bin 4 < ${k}_$m.txt > ${k}_$m.out; echo "$k $m $(date)"; done; done
$C $D/btc_train.bin 4 m < wide_btc.txt > wide_btc.out; echo "wide btc $(date)"
for m in xau btc; do $C $D/${m}_train.bin 4 m < nul_$m.txt > nul_$m.0; for i in $(seq 1 20); do ./flip $i < $D/${m}_train.bin > nul.bin; $C nul.bin 4 m < nul_$m.txt > nul_$m.$i; done; echo "null $m $(date)"; done
echo GRIDS
sed 's/InpRiskPct/InpQtyStep=0.0000001 InpRiskPct/' ../ea/rnd_btc.txt > r_btc.txt; sed 's/InpRiskPct/InpQtyStep=0.0000001 InpRiskPct/;s/spread=[^ ]*/spread=0.15/' ../ea/rnd_pax.txt > r_xau.txt
$C $D/xau_train.bin 4 m < r_xau.txt > r_xau.out; $C $D/btc_train.bin 4 m < r_btc.txt > r_btc.out; echo "ALLDONE $(date)"
