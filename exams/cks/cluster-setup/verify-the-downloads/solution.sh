cd /opt/course/customs/programs || exit
mkdir ../verified
for program in *; do
  # The published files contain only the checksum, but sha512sum also wants to know the name
  if echo "$(cat "../published/$program.sha512")  $program" | sha512sum --check; then
    mv "$program" ../verified
  else
    rm "$program"
  fi
done
