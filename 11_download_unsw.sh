#!/bin/bash
# 下载 UNSW 官网公开的治理文件（委员会职责条款 ToR、学术委员会章程等）到 real_pdfs/
mkdir -p real_pdfs && cd real_pdfs
B=https://www.unsw.edu.au/content/dam/pdfs/governance
for u in \
 $B/02-council-and-committees/audit-committee-tor.pdf \
 $B/02-council-and-committees/risk-membership-tor.pdf \
 $B/02-council-and-committees/finance-membership-tor.pdf \
 $B/02-council-and-committees/remuneration-people-membership-TOR.pdf \
 $B/02-council-and-committees/Information-technology-committee-TOR.pdf \
 $B/02-council-and-committees/hon-degrees-membership-tor.pdf \
 $B/02-council-and-committees/investment-membership-tor.pdf \
 $B/02-council-and-committees/council-appointment-policy.pdf \
 $B/03-academic-board-and-university-committees/academic-board-standing-orders.pdf \
 $B/03-academic-board-and-university-committees/faqs-ab-uni-committees.pdf \
 $B/03-academic-board-and-university-committees/academic-board-membership.pdf \
 $B/03-academic-board-and-university-committees/president-deputy-president-roles.pdf \
 "$B/04-faculty-boards/overview-unsw-governance-framework%20-%202023.pdf" \
 $B/04-faculty-boards/medicine-governance-framework.pdf
do
  f=$(basename "$u" | sed 's/%20/_/g')
  curl -sSL -f -o "$f" "$u" && echo "ok   $f" || echo "FAIL $f"
done
