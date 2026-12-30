folder=/opt/course/warehouse
version() { jq -er '.packages[] | select(.name == "pcre").versionInfo' $folder/sbom.json; }
is_spdx() {
  prints '^SPDX-' jq -r .spdxVersion $folder/sbom.json
  version
}
right_version() {
  local wanted
  wanted=$(version)
  [[ $(tr -d ' \r\n' < $folder/version.txt) == "$wanted" ]] || { echo "The file has $(cat $folder/version.txt)"; return 1; }
}
the_others_run() {
  field deployment/manual '{.spec.replicas}' 0
  field deployment/front '{.status.readyReplicas}' 1
  field deployment/store '{.status.readyReplicas}' 1
}

check 3 "The file sbom.json lists the contents of the right image" is_spdx
check 1 "The version of the package is right" right_version
check 2 "Only the Deployment with this image is stopped" the_others_run
