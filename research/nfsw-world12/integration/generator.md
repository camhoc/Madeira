# Optional guest generator patch

Apply 0015 from the DXMT root after 0001 through 0014. It adds a Python helper and changes only the i386 thunk emitter. The generated C already matches World 12 after 0014. Omit 0015 when reproducing the original archive exactly.

The helper specializes 32 methods by interface and method name. Five setters share two wrapper templates. The other 27 methods add hooks around flushes, native calls, shadow updates and returns. Each insertion requires a unique statement within that method. Review the packed layouts, return offsets and templates before updating the API hash guard for another revision.

Run these checks from the directory named `dxmt` in the full 225 tree using Python 3. The explicit root keeps both the guest and Unix paths independent of the outer checkout layout.

```sh
set -eu
gen=src/d3d9shim/gen_d3d9_thunks.py
python3 -B "$gen" --root .. --check
out=$(mktemp -d)
python3 -B "$gen" --root "$out"
python3 -B "$gen" --root "$out" --check
cmp src/d3d9shim/d3d9shim_thunks.c "$out/dxmt/src/d3d9shim/d3d9shim_thunks.c"
```

On 225 with 0001 through 0015, a fresh regeneration reproduced all seven files byte for byte. The guest thunk file matched the archived World 12 source at SHA-256 `10e7401d0c6cc8dfbf52ca7ca52edb82fb14ce959a9dbd4a8f575f7b40305224`. Tests with a missing statement, a duplicate statement and a changed API hash each stopped generation. These checks cover source generation only.
