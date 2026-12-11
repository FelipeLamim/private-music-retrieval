# Regenerated E3 and E4 catalog references

These five manifests were **regenerated**, not preserved from the original experiment runs. They were rendered from the published generator with CPython 3.10.22 and NumPy 1.26.4. For the track indices used in E3 and E4, their `index`, `pcm_bytes` and `sha256_pcm` values match the historical experiment records. `sha256_pcm` hashes decoded PCM bytes; it is distinct from the output `sha256` recorded in `client.jsonl`.

After `bash scripts/setup.sh` and `source ./env.sh`, regenerate the catalogs and check their audio:

```bash
.venv/bin/python -m pmr.audio.dataset generate --profile full --n-tracks 160 --duration-s 30 --out data/catalog/generated/n160_d30
.venv/bin/python -m pmr.audio.dataset verify data/catalog/generated/n160_d30
for d in 10 30 60 120; do
  .venv/bin/python -m pmr.audio.dataset generate --profile full --n-tracks 10 --duration-s "$d" --out "data/catalog/generated/n10_d${d}"
  .venv/bin/python -m pmr.audio.dataset verify "data/catalog/generated/n10_d${d}"
done
cmp results/catalog_reference/n160_d30.manifest.json data/catalog/generated/n160_d30/manifest.json
for d in 10 30 60 120; do
  cmp "results/catalog_reference/n10_d${d}.manifest.json" "data/catalog/generated/n10_d${d}/manifest.json"
done
```

Compare each generated `manifest.json` with the matching reference here, including the track indices used in `results/experiments/20261121T200141Z_e3_catalog/` and `results/experiments/20261121T200549Z_e4_duration/`. Different CPU or library rounding may change PCM hashes; investigate any mismatch rather than replacing the references. The WAV files can be regenerated and are not published here. Keep these reference manifests in `results/catalog_reference/`: placing a manifest without its WAV files in `data/catalog/generated/` prevents the experiment runner from generating that catalog automatically.
