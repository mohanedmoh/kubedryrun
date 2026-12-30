cd /opt/course/embassy || exit
openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc -keyout noor.key -out noor.csr -subj /CN=noor
chown candidate:candidate noor.key noor.csr
