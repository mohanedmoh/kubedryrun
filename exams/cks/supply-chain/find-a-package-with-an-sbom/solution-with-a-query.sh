# In the other format, "bom document query" can search
cd /opt/course/warehouse || exit
for name in front manual store; do
  bom generate --image-archive "$name.tar" --format tag-value --output "$name.spdx"
  grep -A1 '^PackageName: pcre$' "$name.spdx" || true
done
bom generate --image-archive manual.tar --format json > sbom.json
grep -A9 '^PackageName: pcre$' manual.spdx | sed -n 's/^PackageVersion: //p' > version.txt
kubectl -n warehouse patch deployment manual --patch='{"spec": {"replicas": 0}}'
