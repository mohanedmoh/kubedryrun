cd /opt/course/courthouse || exit
for file in gavel-*.yaml; do
  if openssl dgst -sha256 -verify build.pub -signature "$file.sig" "$file"; then
    newest=$file
  else
    echo "$file" >> refused.txt
  fi
done
# The shell sorts the names, so the last one with a right signature is the newest
cat refused.txt
kubectl apply -f "$newest"
kubectl -n courthouse rollout status deployment gavel --timeout=60s
