# With --recursive, kubectl lists the fields without their descriptions. That is fine too
described() {
  prints 'When it is fed' cat /opt/course/zoo/schedule.txt
  prints 'hour\s+<integer>|The hour of the day' cat /opt/course/zoo/schedule.txt
}
lions_are_fed() {
  local found
  field feeding/lions '{.spec.animal}' lion
  field feeding/lions '{.spec.food}' meat
  field feeding/lions '{.spec.schedule.hour}' 14
  # No days at all means every day
  found=$(kubectl get feeding lions -o json | jq '.spec.schedule.days // [] | unique | length')
  [[ $found == [07] ]] || { echo "they are only fed on $found of 7 days"; return 1; }
}

check 2 "The description of the field was saved" described
check 3 "The lions get meat at 14 o'clock" lions_are_fed
