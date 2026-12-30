cd /opt/course/warehouse || exit
for name in front manual store; do
  bom generate --image-archive "$name.tar" --format json --output "$name.json"
  jq -r --arg name "$name" '.packages[] | select(.name == "pcre") | "\($name) \(.name) \(.versionInfo)"' "$name.json"
done
# Only the image of "manual" has it
cp manual.json sbom.json
jq -r '.packages[] | select(.name == "pcre").versionInfo' sbom.json > version.txt
kubectl -n warehouse scale deployment manual --replicas=0
