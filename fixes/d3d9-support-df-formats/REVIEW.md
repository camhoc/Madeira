# REVIEW d3d9-support-df-formats (author's own check, rule 0f)
- git apply --check: 0001 then 0002 apply cleanly on dxmt 3d62913.
- NOT done: compile, device test. No host test added (20-line change, default path unchanged).
- Safety: default True returns exactly what the old code returned. Only CheckDeviceFormat answers change when set to False.
- Online (rule 14): DXVK PRs 4010, 4011, 1678 (DF formats off on NVIDIA / Prototype / Borderlands 2); DXVK issues: no Arkham Asylum shadow issue; DXMT (3Shain/dxmt) issues and PRs: nothing on d3d9 shadows or DF24; FEX issue 5633 (Arkham crash, unrelated); CrossOver forum Batman AA thread (audio only: FEX_X87REDUCEDPRECISION=1). ProtonDB app 35140 page did not load in search results; not read.
