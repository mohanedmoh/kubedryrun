profile_forbids_both() {
  jq -e '.defaultAction == "SCMP_ACT_ALLOW" and
    ([.syscalls[] | select(.action | test("ERRNO|KILL|TRAP")) | .names[]] | sort == ["mkdir", "mkdirat"])' \
    /var/lib/kubelet/seccomp/armoury/no-folders.json || { echo "The profile does not forbid both calls, or more than these"; return 1; }
}
pod_uses_it() {
  ready pod/packer
  prints '^armoury/no-folders.json' kubectl get pod packer \
    -o jsonpath='{.spec.containers[0].securityContext.seccompProfile.localhostProfile}{.spec.securityContext.seccompProfile.localhostProfile}'
}
# Each folder is removed again, or the next try would fail for another reason
makes_no_folders() {
  ready pod/packer
  kubectl exec packer -- touch /tmp/file
  must_fail kubectl exec packer -- sh -c 'mkdir /tmp/new && rmdir /tmp/new'
}

check 2 "The profile is where the kubelet looks for it, and forbids both calls" profile_forbids_both
check 2 "The Pod uses the profile" pod_uses_it
check 3 "The container writes files, but makes no folders" makes_no_folders
