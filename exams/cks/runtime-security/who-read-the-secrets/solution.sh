# Who read Secrets from outside? "list" returns all of them, with everything in them
cd /opt/course/strongroom || exit
jq -r 'select(.objectRef.resource == "secrets" and .responseStatus.code == 200 and (.sourceIPs[0] | startswith("10.") | not)) |
  "\(.requestReceivedTimestamp) \(.user.username) \(.sourceIPs[0]) \(.verb) \(.objectRef.name)"' audit.log
printf 'user=olga\nip=203.0.113.50\n' > answer.txt

# What else did they do from there? They created a RoleBinding
jq -r 'select(.sourceIPs[0] == "203.0.113.50") |
  "\(.requestReceivedTimestamp) \(.verb) \(.objectRef.resource) \(.objectRef.name) \(.responseStatus.code)"' audit.log
kubectl -n strongroom delete rolebinding system-health
