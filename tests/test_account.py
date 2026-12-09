# 9 Dec: setup must run as the person's OWN GitHub account, never the shared one or someone else's.
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ea_setup as s
ok = lambda c, m: print(("PASS " if c else "FAIL ") + m) or (c or sys.exit(1))
sys.argv = ["ea_setup.py", "--name", "Osheen", "--github", "@Osheen-RanaEA"]
ok(s.wrong_login("osheen-ranaea") is None, "her own login passes (case, @ ignored)")
ok("but your account is" in (s.wrong_login("someone-else") or ""), "another account is refused")
ok("shared EA account" in (s.wrong_login("estateautopilots") or ""), "the shared account is refused")
sys.argv = ["ea_setup.py", "--name", "Osheen"]
ok(s.wrong_login("osheen-ranaea") is None, "without --github any own login passes")
ok(s.wrong_login("EstateAutopilots") is not None, "shared account refused even without --github")
ok(s.arg("--name") == "Osheen", "arg() reads flags")
