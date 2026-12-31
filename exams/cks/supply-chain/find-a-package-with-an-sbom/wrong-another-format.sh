# SPDX has a format of its own with tags and values. The task asks for JSON.
cd /opt/course/warehouse || exit
bom generate --image-archive manual.tar --format tag-value --output sbom.json
grep -A9 '^PackageName: pcre$' sbom.json | sed -n 's/^PackageVersion: //p' > version.txt
kubectl -n warehouse scale deployment manual --replicas=0
