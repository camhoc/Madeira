# REVIEW tls-alert-trace (author's own check, rule 0f)
- git apply --check on willfaust/wine ddf92ba: OK. NOT compiled, NOT device-tested.
- Safety: reads bytes already inspected by ios_sock_tl (b[0] was read before; b[1..6] only when ret_bytes >= 7). Off by default; one getenv, cached.
- Privacy: prints alert level/description and record version only.
- Online (rule 14): Heroic issue 4390 + Heroic wiki "Rockstar Games from Epic Games"; Proton issues ("Epic Online Services" Grand Theft Auto: only the Proton 10.0-2 RC thread 8830, nothing specific); Heroic issues ("Epic Online Services" authenticate: 8 hits, none about GTA V Enhanced); proton-ge-custom issues: 0 hits; generic guides list only connection / verify files / restart launchers. Wine GitLab MRs not searched.
