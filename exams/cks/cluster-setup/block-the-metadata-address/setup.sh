kubectl -n outpost-cloud rollout status deployment metadata --timeout=60s
# The machine sends everything for this address to the Pod that has it
ip=$(kubectl -n outpost-cloud get pod -l app=metadata -o jsonpath='{.items[0].status.podIP}')
device=$(ip route get "$ip" | grep -oP ' dev \K\S+')
ip route replace 169.254.169.254/32 via "$ip" dev "$device" onlink
