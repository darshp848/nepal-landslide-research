Order: fetch_stack.py (Alaska) or fetch_nepal.py (Nepal), ancillary.py, run_breaks.py, objects.py, train.py (Glacier Bay only),
blind.py (blind sheets), score_ste.py, nepal4.py (four Nepal events), build_list.py, finish_list.py, figures.py.
breaks.c is built with: gcc -O3 -march=native -shared -fPIC -o breaks.so breaks.c -lm
practice.py, sel_recall.py, ev_glba.py, view_glba_events.py: tuning on Glacier Bay. readings/: both readers' answers.
The images themselves are not included; the scripts fetch them again without a login. figures.py needs the packet's alaska_cases.csv.

Note on match.py (frozen, so left as it was): its docstring says a match needs an overlap of ">= 20 % of either one". The code,
and the frozen rule in nepalpast2_rule.md, need 20 % of the survey polygon or 50 % of the detected patch. All scores used the code.
