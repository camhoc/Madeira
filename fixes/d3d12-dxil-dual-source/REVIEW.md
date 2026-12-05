# REVIEW d3d12-dxil-dual-source (author's own check, rule 0f)

- Host check: madeira-d3d12/tests/native/dxil_cache_test.c built and run on Linux: 101 passed, 0 failed.
- tests/host/check-config-catalog.py: PASS after regenerating the catalog.
- NOT done: iOS compile of madeira_ir_unix.mm (Apple headers needed), device test.
- Licence: our own code; uses the Metal Shader Converter API already bundled. No outside code copied.
- Safety: the symbol is optional (dlsym, may be NULL -> fix is skipped). Only pixel shaders whose pipeline has a Source1 blend factor change. Off switch dxil-dual-source = 0.
- Online (rule 14): searched for the Metal error text and for Metal Shader Converter dual-source reports; nothing found. API documented in the bundled metal_irconverter.h.
