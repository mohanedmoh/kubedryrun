folder=/opt/course/warehouse
version() { jq -er '.packages[] | select(.name == "pcre").versionInfo' $folder/sbom.json; }
is_spdx() {
  prints '^SPDX-' jq -r .spdxVersion $folder/sbom.json
  version
}
right_version() {
  local wanted
  # As the package manager of the image has it, from the copy that nobody has changed
  wanted=$(tar -xOf /var/lib/kubedryrun/warehouse/manual.tar layer.tar | tar -xOf - --wildcards '*lib/apk/db/installed' |
    awk '/^P:pcre$/ {found = 1} found && /^V:/ {print substr($0, 3); found = 0}')
  [[ -n $wanted && $(tr -d ' \r\n' < $folder/version.txt) == "$wanted" ]] || { echo "The file has $(cat $folder/version.txt)"; return 1; }
}
the_others_run() {
  field deployment/manual '{.spec.replicas}' 0
  field deployment/front '{.status.readyReplicas}' 1
  field deployment/store '{.status.readyReplicas}' 1
}

check 3 "The file sbom.json lists the contents of the right image" is_spdx
check 1 "The version of the package is right" right_version
check 2 "Only the Deployment with this image is stopped" the_others_run
