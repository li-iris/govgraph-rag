#!/bin/bash
# 第 18 步：下载 UNSW 政策库（官网 Browse A-Z 全部 143 份 PDF）到 real_pdfs/，和之前 14 份治理文件放一起，共约 157 份
mkdir -p real_pdfs && cd real_pdfs
B=https://www.unsw.edu.au/content/dam/pdfs/governance/policy
ok=0; fail=0
for p in $(cat ../policy_list.txt); do
  u="$B/${p/#a\//2022-01-policies/}.pdf"
  f="$(basename "$p").pdf"
  [ -s "$f" ] && { ok=$((ok+1)); continue; }
  if curl -sSL -f -m 60 -o "$f" "$u"; then ok=$((ok+1)); else echo "FAIL $p"; rm -f "$f"; fail=$((fail+1)); fi
  sleep 0.3
done
echo "downloaded ok=$ok fail=$fail, total pdfs: $(ls *.pdf | wc -l)"
