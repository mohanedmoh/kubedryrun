# "pcre2" is another package. It is in the image of "front".
cd /opt/course/refinery || exit
bom generate --image-archive front.tar --format json --output sbom.json
jq -r '.packages[] | select(.name | startswith("pcre")).versionInfo' sbom.json > version.txt
kubectl -n refinery scale deployment front --replicas=0
