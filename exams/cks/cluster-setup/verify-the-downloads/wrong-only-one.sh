# There is a second one that somebody has changed.
cd /opt/course/customs || exit
rm programs/kubectl
mkdir verified
mv programs/* verified
